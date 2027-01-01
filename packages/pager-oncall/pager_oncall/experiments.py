"""From suspicion to experiment (TRD 9.0, plan step 8, first version). Five fixed kinds with checked values; a model can only choose one and name the parts.

An experiment is broken into a healthy COPY to see whether it fails like the real shop. Nothing here ever runs on the real one.
"""
from __future__ import annotations
import json

from .words import CALLS, STORES, known, name

KINDS = ("change", "link", "store", "limit", "down")


def key(e: dict) -> str:
    """Two suspicions with the same key are the same experiment, and run once."""
    return {"change": lambda: f"change {e['part']}", "link": lambda: f"link {e['part']} {e['to']} {e['how']}", "store": lambda: f"store {e['part']} {e['how']}",
            "limit": lambda: f"limit {e['part']} {e['what']}", "down": lambda: f"down {e['part']}"}[e["kind"]]()


def parts(e: dict) -> list[str]:
    """Where it is broken: one part, or the two ends of a line."""
    return [e["part"], e["to"]] if e["kind"] == "link" else [e["part"]]


def change(c: dict) -> tuple[dict | None, str]:
    """A change that was really made, as an experiment; or why it can't be one."""
    if c["patch"] is None:
        return None, f"{' and '.join(c['kept'])} may hold a key, and keys never leave the real shop, so it can't be made on a copy"
    return {"kind": "change", "part": c["part"], "words": c["words"], "patch": c["patch"]}, ""


def checked(said: dict, changed: list[dict], seen: dict, blamed: str | None = None) -> tuple[dict | None, str]:
    """What the investigator asked for -> (an experiment we can really do, "") or (None, why not). blamed: the part it accuses, in its own words.

    changed: changes.seen(); seen: {part: {"memory": typical bytes, "cpu": typical cores, "p50": [calm, now]}} from the real shop, before any copy is broken."""
    kind, asked = said.get("kind"), said.get("part") or blamed
    part, to = known(asked), known(said.get("to")) or ""
    if asked and not part:
        return None, f"the shop has no part called “{str(asked)[:40]}”"
    if kind not in KINDS or not part:
        return None, "it says what was seen, not what could have caused it"
    if kind == "change":
        found = next((c for c in changed if c["part"] == part), None)
        return change(found) if found else (None, f"nothing was changed in {name(part)} before it began")
    if kind == "link":
        if (part, to) not in CALLS:
            return None, f"{name(part)} doesn't call {name(to) if to else '“' + str(said.get('to'))[:40] + '”'}"
        how = said.get("how") if said.get("how") in ("closed", "slow") else "closed"
        e = {"kind": kind, "part": part, "to": to, "how": how, "words": f"the line from {name(part)} to {name(to)} is {'blocked' if how == 'closed' else 'slow'}"}
        return (e | {"ms": extra(seen, part)} if how == "slow" else e), ""
    if kind == "store":
        if part not in STORES:
            return None, f"{name(part)} isn't a store"
        how = said.get("how") if said.get("how") in ("slow", "down") else "slow"
        caller = next(a for a, b in CALLS if b == part)
        e = {"kind": kind, "part": part, "how": how, "words": f"the {name(part)} is {how}"}
        return (e | {"ms": extra(seen, caller)} if how == "slow" else e), ""
    if kind == "limit":
        what = "processor" if said.get("what") == "processor" else "memory"
        if changed_it := next((c for c in changed if c["part"] == part and f"new {what} limit" in c["words"]), None):        # the same suspicion in other words, and this one really happened
            return change(changed_it)
        usual = seen.get(part, {}).get({"memory": "memory", "processor": "cpu"}[what])
        if not usual:
            return None, f"how much {what} {name(part)} normally needs was never measured"
        return {"kind": kind, "part": part, "what": what, "amount": max(20, round(0.6 * usual / 2 ** 20)) if what == "memory" else max(1000, round(0.25 * usual * 1e6)),
                "words": f"{name(part)} has too little {what}"}, ""
    return {"kind": kind, "part": part, "words": f"{name(part)} is down"}, ""


def extra(seen: dict, caller: str) -> int:
    """How slow to make it: half of what the caller's typical call lost (most calls ask twice or more), within reason. Fitted before the run, never after."""
    calm, now = (seen.get(caller, {}).get("p50") or [None, None])[:2]
    return 100 if calm is None or now is None or now <= calm else max(20, min(2000, round((now - calm) / 2)))


def do(bench, e: dict) -> None:
    """Break the copy. `bench` is pager_bench.run: its sh, node, pod and network."""
    sh, part = bench.sh, e["part"]
    if e["kind"] == "change":
        fields = e["patch"]["fields"]
        patch = {"spec": {"template": {"spec": {"containers": [{"name": e["patch"]["container"], **fields}]}}}}
        sh(f"kubectl patch deploy/{part} --type=strategic --patch-file=/dev/stdin", stdin=json.dumps(patch))
        # A change that can't even start is a failure too, and then we want to see it fail, not stop here.
        sh(f"kubectl rollout status deploy/{part} --timeout=120s", check=False)
    elif e["kind"] == "link" and e["how"] == "closed":
        bench.node(f"iptables -I FORWARD -s {bench.pod(part)['podIP']} -d {bench.pod(e['to'])['podIP']} -j DROP")
    elif e["kind"] == "link":
        to = json.loads(sh(f"kubectl get service/{e['to']} -o json"))["spec"]["clusterIP"]
        for cmd in ("tc qdisc add dev eth0 root handle 1: prio bands 4 priomap 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0", f"tc qdisc add dev eth0 parent 1:4 handle 40: netem delay {e['ms']}ms",
                    f"tc filter add dev eth0 protocol ip parent 1:0 prio 1 u32 match ip dst {to}/32 flowid 1:4"):
            bench.network(part, cmd)
    elif e["kind"] == "store" and e["how"] == "slow":
        bench.network(part, f"tc qdisc add dev eth0 root netem delay {e['ms']}ms {e['ms'] // 6}ms")
    elif e["kind"] == "limit" and e["what"] == "memory":
        sh(f"kubectl set resources deploy/{part} --limits=memory={e['amount']}Mi --requests=memory=0")
    elif e["kind"] == "limit":
        bench.processor(part, f"{e['amount']} 1000000")
    else:                                                    # a store or a part that is down
        sh(f"kubectl scale deploy/{part} --replicas=0 && kubectl wait --for=delete pod -l app.kubernetes.io/component={part} --timeout=60s", check=False)
