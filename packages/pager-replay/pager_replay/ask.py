"""The questions an investigator asks, and asking them.

    python -m pager_replay.ask WHERE.json QUESTIONS.json ANSWERS.json.gz      ask again, for instance the played-back recording

The list is made from what the shop itself has (names of metrics, services, pods, traces) by fixed templates and a fixed seed: nobody picks. The mix follows
the tools HolmesGPT has: numbers, logs, traces, and the cluster through kubectl. `kubectl logs` isn't there: logs come from Loki, as in our set-up.
"""
from __future__ import annotations
import gzip
import json
import os
import random
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NANO = 10**9
MIX = {"prometheus": 230, "loki": 115, "tempo": 95, "kubernetes": 140}        # more than 500: those the live shop itself answers in two ways fall out (same.py)


def get(url: str, params: dict, timeout=90) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(f"{url}?{urllib.parse.urlencode(params, doseq=True)}", timeout=timeout) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")
    except OSError as e:
        return 0, str(e)


def kubectl(args: list[str], where: dict, timeout=60) -> tuple[int, str]:
    env = {**os.environ, "TZ": "UTC"}
    if where.get("kubeconfig"):
        env |= {"KUBECONFIG": where["kubeconfig"], "PAGER_NOW": str(where["now"])}
    try:
        done = subprocess.run([where.get("kubectl", "kubectl"), *args], capture_output=True, text=True, timeout=timeout, env=env, check=False)
    except subprocess.TimeoutExpired:
        return -1, "no answer in time"
    return done.returncode, done.stdout if done.returncode == 0 else done.stderr


def ask(q: dict, where: dict) -> dict:
    at = time.time()
    if q["store"] == "kubernetes":
        code, text = kubectl(q["args"], where)
        return {"id": q["id"], "ok": code == 0, "at": at, "text": text}
    code, text = get(where[q["store"]] + q["path"], q["params"])
    return {"id": q["id"], "ok": code == 200, "at": at, "text": text}


def ask_all(questions: list[dict], where: dict, hands=4) -> list[dict]:
    with ThreadPoolExecutor(hands) as pool:
        return list(pool.map(lambda q: ask(q, where), questions))


# ---- the list -------------------------------------------------------------------------------------------------------

def values(where, store, path, **params) -> list[str]:
    code, text = get(where[store] + path, params)
    if code != 200:
        raise RuntimeError(f"{store} {path}: {code} {text[:300]}")
    return sorted(json.loads(text)["data"])


def fill(rng: random.Random, templates: list, n: int) -> list:
    """n different ones, taking the templates in turn so that none crowds out the others."""
    out: list = []
    seen: set = set()
    dry = i = 0
    while len(out) < n and dry < 50 * len(templates):
        made = templates[i % len(templates)](rng)
        i += 1
        key = json.dumps(made, sort_keys=True)
        if key in seen:
            dry += 1
            continue
        seen.add(key); out.append(made); dry = 0
    return out


def prometheus(where, now, rng):
    names = values(where, "prometheus", "/api/v1/label/__name__/values")
    services = values(where, "prometheus", "/api/v1/label/service_name/values", **{"match[]": "traces_span_metrics_calls_total"})
    pods = values(where, "prometheus", "/api/v1/label/k8s_pod_name/values", **{"match[]": "k8s_pod_memory_working_set_bytes"})
    labels = values(where, "prometheus", "/api/v1/labels")
    S, P = (lambda r: r.choice(services)), (lambda r: r.choice(pods))
    when = lambda r: now - r.choice((0, 0, 0, 60, 300, 600, 900))
    calls, ms = "traces_span_metrics_calls_total", "traces_span_metrics_duration_milliseconds_bucket"

    def instant(expr):
        return lambda r: {"path": "/api/v1/query", "params": {"query": expr(r), "time": when(r)}}

    def ranged(expr):
        def make(r):
            back, step = r.choice(((600, 15), (900, 30), (1200, 60), (1500, 60)))
            return {"path": "/api/v1/query_range", "params": {"query": expr(r), "start": now - back, "end": now, "step": step}}
        return make
    exprs = [
        lambda r: f'sum(rate({calls}{{service_name="{S(r)}"}}[{r.choice(("1m", "2m", "5m"))}]))',
        lambda r: f'sum by (span_name) (rate({calls}{{service_name="{S(r)}",status_code="STATUS_CODE_ERROR"}}[5m]))',
        lambda r: f'sum by (service_name) (rate({calls}{{status_code="STATUS_CODE_ERROR"}}[{r.choice(("1m", "5m"))}])) / sum by (service_name) (rate({calls}[5m]))',
        lambda r: f'histogram_quantile({r.choice((.5, .9, .95, .99))}, sum by (le) (rate({ms}{{service_name="{S(r)}"}}[{r.choice(("2m", "5m"))}])))',
        lambda r: f'histogram_quantile({r.choice((.5, .95))}, sum by (le, service_name) (rate({ms}[{r.choice(("2m", "5m"))}])))',
        lambda r: f'k8s_pod_memory_working_set_bytes{{k8s_pod_name="{P(r)}"}}',
        lambda r: f'max_over_time(k8s_pod_memory_working_set_bytes{{k8s_pod_name="{P(r)}"}}[10m]) / 1048576',
        lambda r: f'k8s_pod_cpu_usage{{k8s_pod_name="{P(r)}"}}',
        lambda r: f'topk({r.choice((3, 5, 10))}, sum by (k8s_pod_name) ({r.choice(("k8s_pod_cpu_usage", "k8s_pod_memory_working_set_bytes"))}))',
        lambda r: 'sum by (k8s_pod_name) (k8s_container_restarts) > 0',
        lambda r: f'count by (service_name) ({r.choice(names)})',
        lambda r: f'avg by (service_name) ({r.choice(names)})',
        lambda r: r.choice(names),
        lambda r: f'{r.choice(names)}{{service_name="{S(r)}"}}',
        lambda r: f'rate({r.choice([n for n in names if n.endswith("_total")])}[5m])',
        lambda r: f'increase({r.choice([n for n in names if n.endswith("_total")])}[10m])',
    ]
    lists = [
        lambda r: {"path": f"/api/v1/label/{r.choice(labels)}/values", "params": {"start": now - 3600, "end": now}},
        lambda r: {"path": "/api/v1/label/__name__/values", "params": {"match[]": f'{{service_name="{S(r)}"}}', "start": now - 3600, "end": now}},
        lambda r: {"path": "/api/v1/series", "params": {"match[]": f'{r.choice(names)}{{}}', "start": now - 3600, "end": now}},
        lambda r: {"path": "/api/v1/labels", "params": {"match[]": r.choice(names), "start": now - 3600, "end": now}},
    ]
    return [f(e) for e in exprs for f in (instant, ranged)] + lists


def loki(where, now, rng):
    span = {"start": (now - 3600) * NANO, "end": now * NANO}
    services = values(where, "loki", "/loki/api/v1/label/service_name/values", **span)
    labels = values(where, "loki", "/loki/api/v1/labels", **span)
    S = lambda r: r.choice(services)
    words = ("error", "timeout", "failed", "refused", "warn", "exception", "order", "payment", "GET", "500")

    def lines(expr):
        def make(r):
            back = r.choice((300, 900, 1800, 3600))
            return {"path": "/loki/api/v1/query_range", "params": {"query": expr(r), "start": (now - back) * NANO, "end": now * NANO, "limit": r.choice((50, 100, 100, 500, 2000))}}
        return make

    def counts(expr):
        def make(r):
            return {"path": "/loki/api/v1/query_range", "params": {"query": expr(r), "start": (now - 1500) * NANO, "end": now * NANO, "step": r.choice((30, 60))}}
        return make
    return [
        lines(lambda r: f'{{service_name="{S(r)}"}}'),
        lines(lambda r: f'{{service_name="{S(r)}"}} |~ "(?i){r.choice(words)}"'),
        lines(lambda r: f'{{service_name="{S(r)}"}} |= "{r.choice(words)}"'),
        lines(lambda r: f'{{service_name=~".+"}} |~ "(?i){r.choice(words)}"'),
        lines(lambda r: f'{{service_name="{S(r)}"}} | detected_level=~"error|warn|fatal"'),
        counts(lambda r: f'sum by (service_name) (count_over_time({{service_name=~".+"}} |~ "(?i){r.choice(words)}" [{r.choice(("1m", "5m"))}]))'),
        counts(lambda r: f'sum(count_over_time({{service_name="{S(r)}"}}[1m]))'),
        counts(lambda r: f'sum by (detected_level) (rate({{service_name="{S(r)}"}}[{r.choice(("1m", "5m"))}]))'),
        lambda r: {"path": f"/loki/api/v1/label/{r.choice(labels)}/values", "params": span},
        lambda r: {"path": "/loki/api/v1/series", "params": {"match[]": f'{{service_name="{S(r)}"}}', **span}},
    ]


def tempo(where, now, rng):
    span = {"start": now - 1800, "end": now}
    _, text = get(where["tempo"] + "/api/v2/search/tag/resource.service.name/values", span)
    services = sorted(v["value"] for v in json.loads(text)["tagValues"])
    _, text = get(where["tempo"] + "/api/v2/search/tags", span)
    tags = sorted(f'{s["name"]}.{t}' for s in json.loads(text)["scopes"] if s["name"] in ("resource", "span") for t in s["tags"])
    found = []
    for i in range(6):          # traces to open by name, from different minutes
        _, text = get(where["tempo"] + "/api/search", {"q": f'{{ resource.service.name = "{rng.choice(services)}" }}', "start": now - 240 * (i + 1), "end": now - 240 * i, "limit": 40})
        found += [t["traceID"] for t in json.loads(text).get("traces", [])]
    found = sorted(set(found))
    S = lambda r: r.choice(services)

    def search(expr):
        def make(r):
            back, long, limit = r.choice(((0, 60, 1000), (300, 60, 1000), (600, 30, 1000), (0, 300, 1000), (0, 1800, 20)))      # the last one is what HolmesGPT sends if nothing is said
            return {"path": "/api/search", "params": {"q": expr(r), "start": now - back - long, "end": now - back, "limit": limit}}
        return make
    return [
        search(lambda r: f'{{ resource.service.name = "{S(r)}" && status = error }}'),
        search(lambda r: f'{{ resource.service.name = "{S(r)}" && duration > {r.choice(("100ms", "500ms", "1s", "5s"))} }}'),
        search(lambda r: f'{{ resource.service.name = "{S(r)}" }}'),
        search(lambda r: f'{{ resource.service.name = "{S(r)}" }} >> {{ resource.service.name = "{S(r)}" && status = error }}'),
        lambda r: {"path": f"/api/v2/traces/{r.choice(found)}", "params": {}},
        lambda r: {"path": f"/api/v2/traces/{r.choice(found)}", "params": {}},
        lambda r: {"path": f"/api/v2/search/tag/{r.choice(tags)}/values", "params": span},
        lambda r: {"path": "/api/v2/search/tags", "params": {"start": now - r.choice((300, 600, 900, 1800)), "end": now}},
    ]


def kubernetes(where, now, rng):
    names = lambda kind, ns="default": kubectl(["get", kind, "-n", ns, "-o", "jsonpath={.items[*].metadata.name}"], where)[1].split()
    pods, deploys, sets, services, maps = names("pods"), names("deployments"), names("replicasets"), names("services"), names("configmaps")
    system = names("pods", "kube-system")
    kinds = ("pods", "deployments", "replicasets", "services", "endpointslices", "events", "configmaps", "serviceaccounts", "daemonsets", "statefulsets", "jobs", "networkpolicies")
    say = lambda f: lambda r: {"args": f(r)}
    return [say(f) for f in (
        lambda r: ["describe", "pod", r.choice(pods), "-n", "default"],
        lambda r: ["describe", "deployment", r.choice(deploys), "-n", "default"],
        lambda r: ["get", r.choice(kinds), "-n", "default", *r.choice(([], ["-o", "wide"], ["--show-labels"]))],
        lambda r: ["rollout", "history", f"deployment/{r.choice(deploys)}", "-n", "default"],
        lambda r: ["get", "events", "-n", "default", "--field-selector", f"involvedObject.name={r.choice(pods)}"],
        lambda r: ["get", "deployment", r.choice(deploys), "-n", "default", "-o", "yaml"],
        lambda r: ["get", "pod", r.choice(pods), "-n", "default", "-o", "json"],
        lambda r: ["describe", "replicaset", r.choice(sets), "-n", "default"],
        lambda r: ["get", "events", *r.choice((["-A"], ["-n", "default"])), f"--sort-by={r.choice(('.lastTimestamp', '.metadata.creationTimestamp'))}"],
        lambda r: ["get", r.choice(("nodes", "namespaces", "persistentvolumes", "storageclasses", "priorityclasses")), *r.choice(([], ["-o", "wide"], ["-o", "yaml"]))],
        lambda r: ["describe", "service", r.choice(services), "-n", "default"],
        lambda r: ["get", r.choice(("pods", "deployments", "daemonsets", "services")), "-A", *r.choice(([], ["-o", "wide"]))],
        lambda r: ["describe", "node"],
        lambda r: ["get", "replicasets", "-n", "default", "-l", f"app.kubernetes.io/component={r.choice(deploys)}", "-o", r.choice(("wide", "yaml"))],
        lambda r: ["get", "pods", "-n", "default", "-o", "custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[*].image,RESTARTS:.status.containerStatuses[*].restartCount"],
        lambda r: ["get", "configmap", r.choice(maps), "-n", "default", "-o", "yaml"],
        lambda r: ["describe", "pod", r.choice(system), "-n", "kube-system"],
    )]


def questions(where: dict, now: int, seed: int, stores=tuple(MIX)) -> list[dict]:
    out = []
    for store in stores:
        rng = random.Random(f"{seed}-{store}")
        out += [{"id": f"{store}-{i:03}", "store": store, **q} for i, q in enumerate(fill(rng, globals()[store](where, now, rng), MIX[store]))]
    return out


def save(path, data):
    with gzip.open(path, "wt", encoding="utf8") as f:
        json.dump(data, f)


def live(out: Path, where: dict, seed: int, cluster_first) -> int:
    """At the end of a live run. cluster_first() saves the cluster's state and says at which second; the cluster's questions come right with it,
    because the cluster moves on. The other stores keep their past: they are asked afterwards, about the time until that second. Everything is asked twice."""
    cluster = questions(where, 0, seed, ("kubernetes",))
    first = ask_all(cluster, where)
    now = cluster_first()
    second = ask_all(cluster, where)
    time.sleep(max(0, now + 60 - time.time()))         # the last numbers need up to a minute to arrive
    rest = questions(where, now, seed, ("prometheus", "loki", "tempo"))
    first += ask_all(rest, where); time.sleep(20); second += ask_all(rest, where)
    (out / "questions.json").write_text(json.dumps({"now": now, "questions": cluster + rest}))
    save(out / "live-1.json.gz", first); save(out / "live-2.json.gz", second)
    print(f"asked {len(cluster) + len(rest)} questions twice; refused:", sum(not a["ok"] for a in second), flush=True)
    return now


if __name__ == "__main__":
    where, asked = json.loads(Path(sys.argv[1]).read_text()), json.loads(Path(sys.argv[2]).read_text())["questions"]
    start = time.time()
    save(sys.argv[3], ask_all(asked, where))
    print(f"{len(asked)} questions in {time.time() - start:.0f} s")
