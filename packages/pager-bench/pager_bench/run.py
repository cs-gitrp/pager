"""One run on one fresh machine: build the shop, let it sell, break it (or not), write down what happened.

    python -m pager_bench.run --fault payment-link --copy 1 --out out/          one counted run
    python -m pager_bench.run --trial --out out/                                every fault once, one after the other, to set strengths

Standard library only. Needs docker, kind, kubectl and helm, as on GitHub's Ubuntu machines.
The label goes into a file of its own (label.json); nothing in the recording says what was done.
"""
from __future__ import annotations
import argparse
import json
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BENCH, FAULTS = ROOT / "deploy" / "bench", ROOT / "packages" / "pager-bench" / "faults"
SHOP, CHART = "3.2.0", "0.43.1"
IMAGE = "ghcr.io/open-telemetry/demo:" + SHOP + "-"
SOURCE = f"https://raw.githubusercontent.com/open-telemetry/opentelemetry-demo/{SHOP}/src/"
WORK, DATA = Path("/tmp/pager/work"), Path("/tmp/pager/data")
PROM, LOKI, TEMPO = "http://localhost:30090", "http://localhost:30100", "http://localhost:30200"
SERVED = 'span_kind=~"SPAN_KIND_SERVER|SPAN_KIND_CONSUMER"'
START = time.time()


def say(*words):
    print(f"[{time.time() - START:6.0f}s]", *words, flush=True)


def sh(cmd: str, check=True, stdin: str | None = None) -> str:
    done = subprocess.run(cmd, shell=True, input=stdin, capture_output=True, text=True)
    if check and done.returncode:
        raise RuntimeError(f"{cmd}\n{done.stdout[-2000:]}\n{done.stderr[-3000:]}")
    return done.stdout.strip()


def get(url: str, data: bytes | None = None, timeout=30) -> str:
    with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=timeout) as r:
        return r.read().decode()


# ---- the shop -------------------------------------------------------------------------------------------------------

def build(seed: int):
    WORK.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    say("cluster"); sh(f"kind create cluster --config {BENCH / 'kind.yaml'} --wait 120s")
    # Both releases are built on every run, whatever the fault, so that no machine is busier than another.
    for service, theirs, ours in (("payment", "payment/charge.js", "/usr/src/app/charge.js"), ("quote", "quote/app/routes.php", "/var/www/app/routes.php")):
        folder = WORK / service
        folder.mkdir(exist_ok=True)
        name = Path(ours).name
        (folder / name).write_text(sh(f"python3 {FAULTS / 'releases.py'} {service}", stdin=get(SOURCE + theirs)))
        (folder / "Dockerfile").write_text(f"FROM {IMAGE}{service}\nCOPY {name} {ours}\n")
        sh(f"docker build -q -t shop/{service}:3.2.1 {folder} && kind load docker-image shop/{service}:3.2.1 --name shop")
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

def node(cmd: str, check=True) -> str:
    return sh(f"docker exec shop-control-plane sh -c \"{cmd}\"", check)


def pod(app: str, field: str) -> str:
    return sh(f"kubectl get pod -l app.kubernetes.io/component={app} --field-selector=status.phase=Running -o jsonpath='{{.items[0].{field}}}'")


def inside(app: str, cmd: str, check=True):
    """Run a network command where this part lives, from the machine underneath."""
    box = pod(app, "status.containerStatuses[0].containerID").split("//")[1]
    pid = json.loads(node(f"crictl inspect {box}"))["info"]["pid"]
    return node(f"nsenter -t {pid} -n {cmd}", check)


def link(verb: str):
    node(f"iptables -{verb} FORWARD -s {pod('checkout', 'status.podIP')} -d {pod('payment', 'status.podIP')} -j DROP")


# name: (break it, undo it)
WAYS = {
    "payment-release": (lambda: sh("kubectl set image deploy/payment payment=shop/payment:3.2.1"), lambda: sh("kubectl rollout undo deploy/payment")),
    "payment-link": (lambda: link("I"), lambda: link("D")),
    "recommendation-memory": (lambda: sh("kubectl set resources deploy/recommendation --limits=memory=170Mi"), lambda: sh("kubectl rollout undo deploy/recommendation")),
    "database-slow": (lambda: inside("astronomy-db", "tc qdisc add dev eth0 root netem delay 120ms 20ms"), lambda: inside("astronomy-db", "tc qdisc del dev eth0 root")),
    "quote-release": (lambda: sh("kubectl set image deploy/quote quote=shop/quote:3.2.1"), lambda: sh("kubectl rollout undo deploy/quote")),
    "quote-cpu": (lambda: sh("kubectl set resources deploy/quote --limits=cpu=15m"), lambda: sh("kubectl rollout undo deploy/quote")),
    "none": (lambda: None, lambda: None),
}


# ---- what happened ---------------------------------------------------------------------------------------------------

def series(query: str, start: float, end: float, step: int, by: str) -> dict:
    q = urllib.parse.urlencode({"query": query, "start": f"{start:.0f}", "end": f"{end:.0f}", "step": step})
    out: dict = {}
    for s in json.loads(get(f"{PROM}/api/v1/query_range?{q}"))["data"]["result"]:
        out.setdefault(s["metric"].get(by, "?"), {}).update({int(t): float(v) for t, v in s["values"] if v not in ("NaN", "+Inf")})
    return out


def owner(pod_name: str) -> str:
    return re.sub(r"(-[0-9a-f]{6,10})?-[a-z0-9]{5}$", "", pod_name)


QUERIES = {
    "calls": ("service_name", f"sum by (service_name) (increase(traces_span_metrics_calls_total{{{SERVED}}}[1m]))"),
    "failed": ("service_name", f'sum by (service_name) (increase(traces_span_metrics_calls_total{{{SERVED},status_code="STATUS_CODE_ERROR"}}[1m]))'),
    "p95": ("service_name", f"histogram_quantile(0.95, sum by (service_name, le) (increase(traces_span_metrics_duration_milliseconds_bucket{{{SERVED}}}[1m])))"),
    "memory": ("k8s_pod_name", "sum by (k8s_pod_name) (k8s_pod_memory_working_set_bytes)"),
    "cpu": ("k8s_pod_name", "sum by (k8s_pod_name) (k8s_pod_cpu_usage)"),
    "restarts": ("k8s_pod_name", "sum by (k8s_pod_name) (k8s_container_restarts)"),
}


def minutes(fault_at: float, calm: int, trouble: int) -> dict:
    """service -> signal -> {calm: [...], trouble: [...]}, one value a minute, read at the end of each minute."""
    start, end = fault_at - 60 * calm, fault_at + 60 * trouble
    raw = {name: series(q, start + 60, end, 60, by) for name, (by, q) in QUERIES.items()}
    ticks = [int(start + 60 * (i + 1)) for i in range(calm + trouble)]
    out: dict = {}

    def put(service, signal, values):
        out.setdefault(service, {})[signal] = {"calm": values[:calm], "trouble": values[calm:]}

    for service, calls in raw["calls"].items():
        seen = [calls.get(t, 0.0) for t in ticks]
        bad = [raw["failed"].get(service, {}).get(t, 0.0) for t in ticks]
        slow = raw["p95"].get(service, {})
        put(service, "traffic", seen)
        put(service, "errors", [b / c if c >= 1 else None for b, c in zip(bad, seen)])
        put(service, "slowness", [slow.get(t) if c >= 1 else None for t, c in zip(ticks, seen)])
    for signal, how in (("memory", max), ("cpu", sum), ("restarts", sum)):
        parts: dict = {}
        for name, values in raw[signal].items():
            parts.setdefault(owner(name), []).append(values)
        for service, all_pods in parts.items():
            put(service, signal, [how(v) if (v := [p[t] for p in all_pods if t in p]) else None for t in ticks])
    return out


def watch_machine(out: list, stop: threading.Event):
    while not stop.is_set():
        mem = dict(line.split(":") for line in Path("/proc/meminfo").read_text().splitlines())
        kb = lambda k: int(mem[k].split()[0]) // 1024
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
    sh(f"sudo tar --zstd -cf {out / 'metrics.tar.zst'} -C {DATA}/prometheus/snapshots {snap}")
    sh(f"sudo tar --zstd -cf {out / 'logs.tar.zst'} -C {DATA} loki && sudo tar --zstd -cf {out / 'traces.tar.zst'} -C {DATA} tempo && sudo chmod a+r {out}/*")
    say("packed:", sh(f"du -shc {out}/* | tr '\\n' ' '"))


def selling(limit=300):
    """Up is not the same as selling: wait until orders go through."""
    end = time.time() + limit
    while time.time() < end:
        try:
            if series(QUERIES["calls"][1], time.time() - 60, time.time(), 30, "service_name").get("payment"):
                return
        except Exception:                                    # noqa: BLE001 - Prometheus may not be there yet
            pass
        time.sleep(10)
    raise RuntimeError("the shop is up but nobody buys")


def counted(a, out: Path):
    say(f"warming up {a.warm} min"); time.sleep(60 * a.warm)
    say(f"calm {a.calm} min"); time.sleep(60 * a.calm)
    fault_at = time.time()
    WAYS[a.fault][0]()
    say(f"trouble {a.trouble} min (took {time.time() - fault_at:.1f} s to begin)")
    time.sleep(max(0, fault_at + 60 * a.trouble + 20 - time.time()))   # 20 s for the last numbers to arrive
    (out / "signals.json").write_text(json.dumps({"calm": a.calm, "trouble": a.trouble, "minutes": minutes(fault_at, a.calm, a.trouble)}))
    (out / "label.json").write_text(json.dumps({"run": f"{a.fault}-{a.copy}", "fault": a.fault, "copy": a.copy, "seed": a.seed, "at": int(fault_at)}))
    (out / "manifest.json").write_text(json.dumps({"shop": SHOP, "chart": CHART, "start": int(fault_at - 60 * a.calm), "end": int(fault_at + 60 * a.trouble)}))


def trial(out: Path):
    """Every fault once on the same shop, to see that each bites and what it costs. Doesn't count."""
    time.sleep(120)
    names = json.loads(get(f"{PROM}/api/v1/label/__name__/values"))["data"]
    (out / "metric-names.json").write_text(json.dumps(names, indent=0))
    say("metrics kept:", len(names), "| missing:", [q for q in QUERIES if not series(QUERIES[q][1], time.time() - 120, time.time(), 60, QUERIES[q][0])])
    shown = {}
    for fault, (hurt, heal) in WAYS.items():
        at = time.time()
        try:
            hurt()
        except Exception as e:                               # noqa: BLE001 - the others are still worth trying
            say(fault, "DID NOT WORK:", str(e)[-600:]); continue
        time.sleep(200)
        now = minutes(at, 3, 3)
        shown[fault] = now
        say(f"--- {fault}")
        for service, signals in sorted(now.items()):
            row = []
            for signal in ("errors", "slowness", "traffic", "memory", "cpu", "restarts"):
                part = signals.get(signal)
                if part:
                    f = {"memory": lambda x: f"{x / 1048576:.0f}M"}.get(signal, lambda x: f"{x:.2f}" if x < 10 else f"{x:.0f}")
                    row.append(signal[:4] + " " + "/".join("-" if x is None else f(x) for x in part["calm"][-1:] + part["trouble"]))
            print(f"    {service:22}", " | ".join(row), flush=True)
        heal()
        sh("kubectl rollout status deploy/payment deploy/quote deploy/recommendation --timeout=120s", check=False)
        time.sleep(75)
    (out / "trial.json").write_text(json.dumps(shown))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fault", choices=WAYS, default="none")
    p.add_argument("--copy", type=int, default=1)
    p.add_argument("--seed", type=int)
    p.add_argument("--warm", type=int, default=4)
    p.add_argument("--calm", type=int, default=10)
    p.add_argument("--trouble", type=int, default=12)
    p.add_argument("--trial", action="store_true")
    p.add_argument("--out", type=Path, default=Path("out"))
    a = p.parse_args()
    a.seed = a.seed or 1000 * (1 + list(WAYS).index(a.fault)) + a.copy
    a.out.mkdir(parents=True, exist_ok=True)
    usage, stop = [], threading.Event()
    threading.Thread(target=watch_machine, args=(usage, stop), daemon=True).start()
    try:
        build(a.seed)
        selling()
        up = time.time() - START
        say(f"it sells, {up:.0f} s after the start")
        trial(a.out) if a.trial else counted(a, a.out)
        pack(a.out)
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
