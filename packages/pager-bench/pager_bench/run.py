"""One run on one fresh machine: build the shop, let it sell, break it (or not), write down what happened.

    python -m pager_bench.run --fault payment-link --copy 1 --out out/          one counted run
    python -m pager_bench.run --trial payment-link quote-cpu=1000 --out out/    a few faults one after the other, to set strengths

Standard library only. Needs docker, kind, kubectl and helm, as on GitHub's Ubuntu machines.
The label goes into a file of its own (label.json); nothing in the recording says what was done.
"""
from __future__ import annotations
import argparse
import gzip
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .fixes import fixes

ROOT = Path(__file__).resolve().parents[3]
BENCH, FAULTS = ROOT / "deploy" / "bench", ROOT / "packages" / "pager-bench" / "faults"
SHOP, CHART = "3.2.0", "0.43.1"
IMAGE = "ghcr.io/open-telemetry/demo:" + SHOP + "-"
SOURCE = f"https://raw.githubusercontent.com/open-telemetry/opentelemetry-demo/{SHOP}/src/"
WORK, DATA = Path("/tmp/pager/work"), Path("/tmp/pager/data")
PROM, LOKI, TEMPO = (os.environ.get(k, v) for k, v in (("PROM", "http://localhost:30090"), ("LOKI", "http://localhost:30100"), ("TEMPO", "http://localhost:30200")))
SERVED = 'span_kind=~"SPAN_KIND_SERVER|SPAN_KIND_CONSUMER"'
START = time.time()
BLANK = 2           # minutes without any measurement that a run may have


def say(*words):
    print(f"[{time.time() - START:6.0f}s]", *words, flush=True)


def sh(cmd: str, check=True, stdin: str | None = None) -> str:
    done = subprocess.run(cmd, shell=True, input=stdin, capture_output=True, text=True, check=False)          # noqa: S602 - our own pipelines; nothing typed by others gets in
    if check and done.returncode:
        raise RuntimeError(f"{cmd}\n{done.stdout[-2000:]}\n{done.stderr[-3000:]}")
    return done.stdout.strip()


def get(url: str, data: bytes | None = None, timeout=30) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=timeout) as r:
        return r.read().decode()


# ---- the shop -------------------------------------------------------------------------------------------------------

RELEASES = {"3.2.1": "bug", "same": "harmless"}       # tag: what is in it. "same" changes nothing: it tells "somebody touched it" from "it is broken"


def build(seed: int, releases: dict | None = None):
    """releases: {service: {tag: bug | harmless}}, for a live run whose tags give nothing away."""
    WORK.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    say("cluster"); sh(f"kind create cluster --config {BENCH / 'kind.yaml'} --wait 120s")
    # Every release is built on every run, whatever the fault, so that no machine is busier than another.
    for service, theirs, ours in (("payment", "payment/charge.js", "/usr/src/app/charge.js"), ("quote", "quote/app/routes.php", "/var/www/app/routes.php")):
        folder = WORK / service
        folder.mkdir(exist_ok=True)
        name = Path(ours).name
        original = get(SOURCE + theirs)
        for tag, what in (releases or {}).get(service, RELEASES).items():
            (folder / name).write_text(sh(f"python3 {FAULTS / 'releases.py'} {service} {STRENGTH.get(service + '-release', '')}", stdin=original) if what == "bug" else original)
            (folder / "Dockerfile").write_text(f"FROM {IMAGE}{service}\nCOPY {name} {ours}\n")
            sh(f"docker build -q -t shop/{service}:{tag} {folder} && kind load docker-image shop/{service}:{tag} --name shop")
    say("releases built")
    visitors = sh(f"python3 {FAULTS / 'visitors.py'}", stdin=get(SOURCE + "load-generator/locustfile.py"))
    (WORK / "locustfile.py").write_text(visitors + "\n")
    (WORK / "seed.py").write_text(f"import random\nrandom.seed({seed})\n")
    sh(f"kubectl create configmap visitors --from-file={WORK / 'locustfile.py'} --from-file={WORK / 'seed.py'}")
    sh(f"kubectl apply -f {BENCH / 'backends.yaml'}")
    sh("helm install shop opentelemetry-demo --repo https://open-telemetry.github.io/opentelemetry-helm-charts "
       f"--version {CHART} -f {BENCH / 'shop-values.yaml'}")
    say("installed, waiting for every part")
    wait_ready(900)
    say("all parts up:", sh("kubectl get pods --no-headers | wc -l"), "pods")


def wait_ready(limit: int):
    end = time.time() + limit
    while time.time() < end:
        rows = [r.split() for r in sh("kubectl get pods --no-headers", check=False).splitlines()]
        late = [r for r in rows if len(r) > 2 and (r[2] != "Running" or r[1].split("/")[0] != r[1].split("/")[1])]
        if rows and not late:
            return
        time.sleep(5)
    raise RuntimeError("not ready: " + "; ".join(" ".join(r[:4]) for r in late) + "\n" + sh("kubectl get events --sort-by=.lastTimestamp | tail -30", check=False))


# ---- the six ways to break it ----------------------------------------------------------------------------------------

def node(cmd: str) -> str:
    """On the machine underneath the shop, where nobody inside the shop can see it."""
    done = subprocess.run(["docker", "exec", "shop-control-plane", "sh", "-c", cmd], capture_output=True, text=True, check=False)
    if done.returncode:
        raise RuntimeError(f"{cmd}\n{done.stdout[-1000:]}\n{done.stderr[-2000:]}")
    return done.stdout.strip()


def pod(app: str) -> dict:
    """The one that serves now: not one on its way out."""
    found = json.loads(sh(f"kubectl get pod -l app.kubernetes.io/component={app} -o json"))["items"]
    return max((p for p in found if not p["metadata"].get("deletionTimestamp") and p["status"]["phase"] == "Running"), key=lambda p: p["metadata"]["creationTimestamp"])["status"]


def box(app: str) -> str:
    return pod(app)["containerStatuses"][0]["containerID"].split("//")[1]


def release(app: str, tag: str):
    sh(f"kubectl set image deploy/{app} {app}=shop/{app}:{tag} && kubectl rollout status deploy/{app} --timeout=120s")


def network(app: str, cmd: str):
    pid = json.loads(node(f"crictl inspect {box(app)}"))["info"]["pid"]
    node(f"nsenter -t {pid} -n {cmd}")


BLOCKED: list = []   # to open it again: both ends may have moved by then


def link():
    rule = f"FORWARD -s {pod('checkout')['podIP']} -d {pod('payment')['podIP']} -j DROP"
    node(f"iptables -I {rule}")
    BLOCKED.append(rule)


def processor(app: str, share: str):
    """share: microseconds of work allowed in each period, as the kernel writes it."""
    node(f'f=$(find /sys/fs/cgroup -type d -name "*{box(app)}*" | head -1); test -n "$f" && echo "{share}" > "$f/cpu.max"')


def also(*steps):
    for step in steps:
        step()


# name: (break it with this strength, undo it). The strengths of the counted runs are in STRENGTH and nowhere else.
# A blocked link and too little processor come right after a harmless release of the same service, so that a new pod in itself gives nothing away.
WAYS = {
    "payment-release": (lambda _: release("payment", "3.2.1"), lambda: sh("kubectl rollout undo deploy/payment")),
    "payment-link": (lambda _: also(lambda: release("payment", "same"), link), lambda: also(lambda: node(f"iptables -D {BLOCKED.pop()}"), lambda: sh("kubectl rollout undo deploy/payment"))),
    "recommendation-memory": (lambda mb: sh(f"kubectl set resources deploy/recommendation --limits=memory={mb}Mi"), lambda: sh("kubectl rollout undo deploy/recommendation")),
    "database-slow": (lambda ms: network("astronomy-db", f"tc qdisc add dev eth0 root netem delay {ms}ms {ms // 6}ms"), lambda: network("astronomy-db", "tc qdisc del dev eth0 root")),
    "quote-release": (lambda _: release("quote", "3.2.1"), lambda: sh("kubectl rollout undo deploy/quote")),
    "quote-cpu": (lambda us: also(lambda: release("quote", "same"), lambda: processor("quote", f"{us} 1000000")), lambda: sh("kubectl rollout undo deploy/quote")),
    "quote-same": (lambda _: release("quote", "same"), lambda: sh("kubectl rollout undo deploy/quote")),
    "none": (lambda _: None, lambda: None),
}
# MB, milliseconds, microseconds of work a second, and microseconds a quote's item takes to look up.
# Both quote faults are strong enough that orders fail, so that how bad it is can't tell them apart.
STRENGTH = {"recommendation-memory": 110, "database-slow": 120, "quote-cpu": 1500, "quote-release": 150000}


# ---- what happened ---------------------------------------------------------------------------------------------------

def series(query: str, start: float, end: float, step: int, by: str) -> dict:
    q = urllib.parse.urlencode({"query": query, "start": round(start), "end": round(end), "step": step})
    out: dict = {}
    for s in json.loads(get(f"{PROM}/api/v1/query_range?{q}"))["data"]["result"]:
        out.setdefault(s["metric"].get(by, "?"), {}).update({int(t): float(v) for t, v in s["values"] if v not in ("NaN", "+Inf")})
    return out


def owner(pod_name: str) -> str:
    return re.sub(r"(-[0-9a-f]{6,10})?-[a-z0-9]{5}$", "", pod_name)


QUERIES = {
    "calls": ("service_name", f"sum by (service_name) (increase(traces_span_metrics_calls_total{{{SERVED}}}[1m]))"),
    "failed": ("service_name", f'sum by (service_name) (increase(traces_span_metrics_calls_total{{{SERVED},status_code="STATUS_CODE_ERROR"}}[1m]))'),
    **{f"p{round(100 * cut)}": ("service_name", f"histogram_quantile({cut}, sum by (service_name, le) (increase(traces_span_metrics_duration_milliseconds_bucket{{{SERVED}}}[1m])))") for cut in (.95, .75, .5)},
    "memory": ("k8s_pod_name", "sum by (k8s_pod_name) (k8s_pod_memory_working_set_bytes)"),
    "cpu": ("k8s_pod_name", "sum by (k8s_pod_name) (k8s_pod_cpu_usage)"),
    "restarts": ("k8s_pod_name", "sum by (k8s_pod_name) (k8s_container_restarts)"),
    # The share of a minute in which something in the part stood waiting for its turn.
    **{f"waits_{what}": ("pod", f"sum by (pod) (rate(container_pressure_{what}_waiting_seconds_total[1m]))") for what in ("cpu", "memory", "io")},
}

TOOK = f"sum by (service_name, le) (increase(traces_span_metrics_duration_milliseconds_bucket{{{SERVED}}}[1m]))"


def took(start: float, end: float) -> dict:
    """{service: {moment: {edge: calls of that minute that took up to so many ms, and longer than the edge before}}}. Edges without a call are left out."""
    q = urllib.parse.urlencode({"query": TOOK, "start": round(start), "end": round(end), "step": 60})
    upto: dict = {}
    for s in json.loads(get(f"{PROM}/api/v1/query_range?{q}"))["data"]["result"]:
        for t, v in s["values"]:
            upto.setdefault(s["metric"].get("service_name", "?"), {}).setdefault(int(t), {})[s["metric"]["le"]] = float(v)
    out: dict = {}
    for service, moments in upto.items():
        for t, edges in moments.items():
            below, here = 0.0, {}
            for le in sorted(edges, key=float):
                if (n := round(edges[le] - below, 2)) > 0:
                    here[le] = n
                below = edges[le]
            out.setdefault(service, {})[t] = here
    return out


def minutes(fault_at: int, calm: int, trouble: int, blanks: int = BLANK) -> dict:
    """service -> signal -> {calm: [...], trouble: [...]}, one value a minute, read at the end of each minute.

    Whole seconds only: Prometheus answers on whole steps, and half a second of difference once left every minute blank."""
    start, end = fault_at - 60 * calm, fault_at + 60 * trouble
    raw = {name: series(q, start + 60, end, 60, by) for name, (by, q) in QUERIES.items()}
    ticks = [start + 60 * (i + 1) for i in range(calm + trouble)]
    # A minute in which nobody was called at all is a hole in the recording, not an empty shop.
    blank = {t for t in ticks if not any(v.get(t) for v in raw["calls"].values())}
    if len(blank) > blanks:
        raise RuntimeError(f"{len(blank)} of {len(ticks)} minutes have no measurements: the clock or the recording is off")
    out: dict = {}
    times = took(start + 60, end)

    def put(service, signal, values):
        out.setdefault(service, {})[signal] = {"calm": values[:calm], "trouble": values[calm:]}

    for service, calls in raw["calls"].items():
        seen = [None if t in blank else calls.get(t, 0.0) for t in ticks]
        bad = [raw["failed"].get(service, {}).get(t, 0.0) for t in ticks]
        put(service, "traffic", seen)
        put(service, "errors", [b / c if c and c >= 1 else None for b, c in zip(bad, seen, strict=True)])
        for cut in ("p95", "p75", "p50"):
            put(service, cut, [raw[cut].get(service, {}).get(t) if c and c >= 1 else None for t, c in zip(ticks, seen, strict=True)])
        put(service, "took", [None if t in blank else times.get(service, {}).get(t, {}) for t in ticks])
    for signal, how in (("memory", max), ("cpu", sum), ("restarts", sum), ("waits_cpu", max), ("waits_memory", max), ("waits_io", max)):
        parts: dict = {}
        for name, values in raw[signal].items():
            parts.setdefault(owner(name), []).append(values)
        for service, all_pods in parts.items():
            put(service, signal, [how(v) if (v := [p[t] for p in all_pods if t in p]) else None for t in ticks])
    return out


def quarter_minutes(fault_at: int, calm: int, trouble: int) -> dict:
    """The same questions every 15 seconds, for pictures: {question: {service: [[seconds after the fault, value], ...]}}."""
    out = {}
    for name, (by, q) in QUERIES.items():
        found = series(q, fault_at - 60 * calm, fault_at + 60 * trouble, 15, by)
        out[name] = {who: [[t - fault_at, round(v, 4)] for t, v in sorted(values.items())] for who, values in found.items()}
    return out


def watch_machine(out: list, stop: threading.Event):
    while not stop.is_set():
        mem = dict(line.split(":") for line in Path("/proc/meminfo").read_text().splitlines())
        kb = lambda k, mem=mem: int(mem[k].split()[0]) // 1024
        disk = sh("df -m / | tail -1").split()
        out.append({"t": int(time.time()), "used_mb": kb("MemTotal") - kb("MemAvailable"), "total_mb": kb("MemTotal"),
                    "load": float(Path("/proc/loadavg").read_text().split()[0]), "disk_used_mb": int(disk[2]), "disk_free_mb": int(disk[3])})
        stop.wait(20)


def pack(out: Path):
    """The whole recording, so that a better question can be asked later without running again."""
    snap = json.loads(get(f"{PROM}/api/v1/admin/tsdb/snapshot", data=b""))["data"]["name"]
    for url in (f"{LOKI}/flush", f"{TEMPO}/flush"):
        try:
            get(url, data=b"")
        except Exception as e:                               # noqa: BLE001 - a missing flush only costs the last minutes
            say("flush:", url, e)
    time.sleep(10)
    for kind in ("events", "pods", "deployments", "replicasets"):
        (out / f"{kind}.json").write_text(sh(f"kubectl get {kind} -o json"))
    # Both stores go on writing while they run, and a file that changes under our hands spoils the copy. So they stop first.
    sh("kubectl scale deploy/loki deploy/tempo --replicas=0 && kubectl wait --for=delete pod -l 'app in (loki, tempo)' --timeout=90s")
    sh(f"sudo tar -czf {out / 'metrics.tar.gz'} -C {DATA}/prometheus/snapshots {snap}")
    sh(f"sudo tar -czf {out / 'logs.tar.gz'} -C {DATA} loki && sudo tar -czf {out / 'traces.tar.gz'} -C {DATA} tempo && sudo chmod a+r {out}/*")
    say("packed:", sh(f"du -shc {out}/* | tr '\\n' ' '"))


def cluster(out: Path) -> int:
    """The cluster's own database, every key as it is at this second, so that a real API server can play it back. No secrets. Says which second."""
    from pager_replay.play import packed_keys
    now, keys = round(time.time()), "/etc/kubernetes/pki/etcd/"
    found = json.loads(sh("kubectl -n kube-system exec etcd-shop-control-plane -- etcdctl --cacert=" + keys + "ca.crt --cert=" + keys + "server.crt --key=" + keys + "server.key get /registry --prefix -w json"))
    lines = packed_keys(found)
    with gzip.open(out / "kubernetes.jsonl.gz", "wt") as f:
        f.writelines(json.dumps(kv) + "\n" for kv in lines)
    say(f"the cluster's state: {len(lines)} keys")
    return now


def selling(limit=300):
    """Up is not the same as working: wait until orders go through and measurements, logs and traces all arrive."""
    def asked(url):
        try:
            return json.loads(get(url))
        except Exception:                                    # noqa: BLE001 - not there yet
            return {}
    end, late = time.time() + limit, []
    while time.time() < end:
        now = round(time.time())
        logs = urllib.parse.urlencode({"query": 'sum(count_over_time({service_name=~".+"}[2m]))', "time": now})
        late = [name for name, there in {
            "orders": any(r["metric"].get("service_name") == "payment" for r in asked(f"{PROM}/api/v1/query?" + urllib.parse.urlencode({"query": QUERIES["calls"][1]})).get("data", {}).get("result", [])),
            "logs": asked(f"{LOKI}/loki/api/v1/query?{logs}").get("data", {}).get("result"),
            "traces": asked(f"{TEMPO}/api/search?limit=1&start={now - 300}&end={now}").get("traces"),
        }.items() if not there]
        if not late:
            return
        time.sleep(10)
    print(sh("kubectl logs deploy/loki --tail=15; kubectl logs ds/otel-collector-agent --tail=15", check=False)[-6000:], flush=True)
    raise RuntimeError("the shop is up, but these never arrived: " + ", ".join(late))


def counted(a, out: Path):
    say(f"warming up {a.warm} min"); time.sleep(60 * a.warm)
    say(f"calm {a.calm} min"); time.sleep(60 * a.calm)
    fault_at = round(time.time())
    WAYS[a.fault][0](STRENGTH.get(a.fault))
    say(f"trouble {a.trouble} min (took {time.time() - fault_at:.1f} s to begin)")
    time.sleep(max(0, fault_at + 60 * a.trouble + 20 - time.time()))   # 20 s for the last numbers to arrive
    (out / "signals.json").write_text(json.dumps({"calm": a.calm, "trouble": a.trouble, "minutes": minutes(fault_at, a.calm, a.trouble)}))
    (out / "label.json").write_text(json.dumps({"run": f"{a.fault}-{a.copy}", "fault": a.fault, "strength": a.strength, "copy": a.copy, "seed": a.seed, "at": int(fault_at)}))      # from here on the run is finished
    end = int(fault_at + 60 * a.trouble)
    try:
        if a.ask:
            from pager_replay.ask import live
            end = live(out, {"prometheus": PROM, "loki": LOKI, "tempo": TEMPO}, a.seed, lambda: cluster(out))
        else:
            end = cluster(out)
    except Exception as e:
        if a.ask:
            raise
        say("no copy of the cluster:", str(e)[-600:])
    (out / "manifest.json").write_text(json.dumps({"shop": SHOP, "chart": CHART, "start": int(fault_at - 60 * a.calm), "end": end,
                                                   "kubernetes": json.loads(sh("kubectl version -o json"))["serverVersion"]["gitVersion"]}))
    try:
        (out / "fine.json").write_text(json.dumps(quarter_minutes(fault_at, a.calm, a.trouble)))
    except Exception as e:                                   # noqa: BLE001 - only the pictures need it
        say("no fine copy:", e)


def fixed(a, out: Path):
    """Break it, wait, try one fix, and go on recording. Four minutes of trouble first, then ten to see what the fix does."""
    words, kind, do = fixes(sys.modules[__name__])[a.fault][a.fix]
    say(f"warming up {a.warm} min"); time.sleep(60 * a.warm)
    say(f"calm {a.calm} min"); time.sleep(60 * a.calm)
    fault_at = round(time.time())
    WAYS[a.fault][0](STRENGTH.get(a.fault))
    say(f"broken; the fix comes at {a.wait} min"); time.sleep(max(0, fault_at + 60 * a.wait - time.time()))
    fix_at, went = round(time.time()), "done"
    try:
        do()
    except Exception as e:                                   # noqa: BLE001 - a fix that can't be carried out is an answer too
        went = "could not be carried out: " + str(e)[-600:]
    took = round(time.time() - fix_at, 1)
    say(f"{words}: {went} ({took} s)")
    total = a.wait + a.after
    time.sleep(max(0, fault_at + 60 * total + 20 - time.time()))
    # A fix may close the shop for a while. Minutes without a single call are then the finding, not a broken recording.
    (out / "signals.json").write_text(json.dumps({"calm": a.calm, "trouble": total, "minutes": minutes(fault_at, a.calm, total, blanks=total)}))
    (out / "fine.json").write_text(json.dumps(quarter_minutes(fault_at, a.calm, total)))
    (out / "label.json").write_text(json.dumps({"run": f"{a.fault}+{a.fix}-{a.copy}", "fault": a.fault, "copy": a.copy, "seed": a.seed, "at": fault_at,
                                                "fix": a.fix, "words": words, "kind": kind, "fix_at": fix_at - fault_at, "fix_took": took, "fix_went": went}))


def trial(out: Path, steps: list):
    """Faults one after the other on the same shop, to see that each bites and what it costs. Doesn't count.

    A step is a fault's name, with another strength if wanted: quote-cpu=1000."""
    time.sleep(120)
    names = json.loads(get(f"{PROM}/api/v1/label/__name__/values"))["data"]
    (out / "metric-names.json").write_text(json.dumps(names, indent=0))
    say("metrics kept:", len(names), "| missing:", [q for q in QUERIES if not series(QUERIES[q][1], time.time() - 120, time.time(), 60, QUERIES[q][0])])
    shown = {}
    for step in steps:
        fault, _, other = step.partition("=")
        hurt, heal = WAYS[fault]
        at = round(time.time())
        try:
            hurt(int(other) if other else STRENGTH.get(fault))
        except Exception as e:                               # noqa: BLE001 - the others are still worth trying
            say(step, "DID NOT WORK:", str(e)[-600:]); continue
        time.sleep(200)
        now = minutes(at, 3, 3)
        shown[step] = {"at": at, "minutes": now}
        say(f"--- {step}")
        for service, signals in sorted(now.items()):
            row = []
            for signal in ("errors", "p95", "p50", "traffic", "memory", "cpu", "waits_cpu", "waits_io", "restarts"):
                part = signals.get(signal)
                if part:
                    f = {"memory": lambda x: f"{x / 1048576:.0f}M"}.get(signal, lambda x: f"{x:.2f}" if x < 10 else f"{x:.0f}")
                    row.append(signal.replace("waits_", "waits ") + " " + "/".join("-" if x is None else f(x) for x in part["calm"][-1:] + part["trouble"]))
            print(f"    {service:22}", " | ".join(row), flush=True)
        heal()
        sh("kubectl rollout status deploy/payment deploy/quote deploy/recommendation --timeout=120s", check=False)
        time.sleep(75)
    (out / "trial.json").write_text(json.dumps(shown))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fault", default="none", metavar="FAULT[=STRENGTH]", help=f"one of {', '.join(WAYS)}. Another strength never counts")
    p.add_argument("--copy", type=int, default=1)
    p.add_argument("--seed", type=int)
    p.add_argument("--warm", type=int, default=4)
    p.add_argument("--calm", type=int, default=10)
    p.add_argument("--trouble", type=int, default=12)
    p.add_argument("--ask", action="store_true", help="ask the live shop 580 questions at the end, to compare with the recording (docs/proof/PLAYBACK.md)")
    p.add_argument("--trial", nargs="+", metavar="FAULT[=STRENGTH]")
    p.add_argument("--fix", help="try this fix on the broken copy (fixes.py)")
    p.add_argument("--wait", type=int, default=4, help="minutes of trouble before the fix")
    p.add_argument("--after", type=int, default=10, help="minutes recorded after the fix")
    p.add_argument("--out", type=Path, default=Path("out"))
    a = p.parse_args()
    a.fault, _, other = a.fault.partition("=")
    if a.fault not in WAYS:
        p.error(f"there is no fault {a.fault}")
    if other:
        STRENGTH[a.fault] = int(other)                       # before the releases are built: one of them carries it
    a.strength = STRENGTH.get(a.fault)
    a.seed = a.seed or 1000 * (1 + list(WAYS).index(a.fault)) + a.copy
    a.out.mkdir(parents=True, exist_ok=True)
    usage: list[dict] = []
    stop = threading.Event()
    threading.Thread(target=watch_machine, args=(usage, stop), daemon=True).start()
    try:
        build(a.seed)
        selling()
        up = time.time() - START
        say(f"it sells, {up:.0f} s after the start")
        trial(a.out, a.trial) if a.trial else fixed(a, a.out) if a.fix else counted(a, a.out)
        try:
            pack(a.out)
        except Exception as e:                               # noqa: BLE001 - the measurements are saved: this run is finished and must not be started again
            say("NOT PACKED:", str(e)[-1500:])
    except Exception:
        print(sh("kubectl get pods -o wide; kubectl top nodes; free -m; df -h /", check=False), file=sys.stderr)
        raise
    finally:
        stop.set()
        (a.out / "machine.json").write_text(json.dumps(usage))
        if usage:
            say("most memory used:", max(u["used_mb"] for u in usage), "of", usage[0]["total_mb"], "MB | least disk left:", min(u["disk_free_mb"] for u in usage),
                "MB | highest load:", max(u["load"] for u in usage))
    say("done")


if __name__ == "__main__":
    main()
