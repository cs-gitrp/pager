"""The fixes Pager may try on a copy, and with a person's Yes on the real shop. A closed list: each has checked values and, where there is one, its way back (TRD 9.1).

The words promise nothing. What a fix does is measured on a broken copy first. But they must say what will be done: a Yes is given to the words.
only: "copy" marks what merely takes our own hand off the copy again. It proves the cause and can't be asked for: the real shop may have nothing of the kind to take back.
"""
from __future__ import annotations
import json
import re

from .words import CALLS, NAMES, cap, name

VERBS = ("undo", "restart", "scale", "memory", "open", "reset", "processor")
FREE = "max 100000"            # no limit on the processor, as the kernel writes it
# What restarting everything touches: the shop's own parts, not the visitors and not our measuring.
ALL = list(NAMES)


def tries(cause: dict, hurt: list[str]) -> list[dict]:
    """Six things an engineer on call might really do about this cause. hurt: the parts that suffer, the worst first. The first one takes the cause away."""
    part = cause["part"]
    target = cause.get("to") or part
    caller = next((a for a, b in CALLS if b == target and a in hurt), next((a for a, b in CALLS if b == target), "frontend"))
    first = {
        "change": {"id": "undo", "verb": "undo", "part": part, "words": f"Undo {cause['words']}"},
        "limit": {"id": "undo", "verb": "processor", "part": part, "words": f"Take the brake off the processor of {name(part)}"} if cause.get("what") == "processor"
                 else {"id": "undo", "verb": "undo", "part": part, "only": "copy", "words": f"Take the memory limit off {name(part)} again"},
        "link": {"id": "undo", "verb": "reset", "part": part, "words": f"Take the delay off the line from {name(part)} to {name(cause.get('to', ''))}"} if cause.get("how") == "slow"
                else {"id": "undo", "verb": "open", "part": part, "to": cause.get("to"), "words": f"Open the line from {name(part)} to {name(cause.get('to', ''))}"},
        "store": {"id": "undo", "verb": "reset" if cause.get("how") == "slow" else "scale", "part": part, "n": 1, "words": f"Put the {name(part)} back as it was"},
        "down": {"id": "undo", "verb": "scale", "part": part, "n": 1, "words": f"Start {name(part)} again"},
    }[cause["kind"]]
    return [
        first,
        {"id": "restart", "verb": "restart", "parts": [target], "words": f"Restart {name(target)}"},
        {"id": "two", "verb": "scale", "part": target, "n": 2, "words": f"Run twice as many copies of {name(target)}"},
        {"id": "memory", "verb": "memory", "part": target, "words": f"Give {name(target)} twice the memory"},
        {"id": "restart-caller", "verb": "restart", "parts": [caller], "words": f"Restart {name(caller)}"},
        {"id": "restart-all", "verb": "restart", "parts": ALL, "words": "Restart the whole shop"},
    ]


def checked(r: dict) -> dict:
    parts = r.get("parts") or [r.get("part")]
    if r.get("verb") not in VERBS or any(p not in NAMES for p in parts) or (r["verb"] == "scale" and r.get("n") not in (1, 2)) or (r["verb"] == "open" and r.get("to") not in NAMES) \
            or not re.fullmatch(r"(max|\d{1,7}) \d{4,7}", r.get("share", FREE)) or not re.fullmatch(r"\d{1,9}", str(r.get("to_revision", 1))):
        raise ValueError(f"not a fix on the list: {json.dumps(r)[:200]}")
    return r


def way_back(bench, r: dict) -> dict | None:
    """What would put it back, as another fix, or nothing where there is none. Asked before anything is touched: a fix can go in and then never come up, and that is when it is needed most.
    It names the version to go back to, so that it does nothing where the fix never went in: "undo the last change" would bring the outage's own change back, or take an innocent one."""
    verb, part = checked(r)["verb"], str(r.get("part"))
    if verb in ("undo", "memory", "scale"):
        now = json.loads(bench.sh(f"kubectl get deploy/{part} -o json"))
        if verb == "scale":
            was = now["spec"]["replicas"]
            return {"id": "back", "verb": "scale", "part": part, "n": was, "words": f"{cap(name(part))}: back to {was}"} if was in (1, 2) and was != r["n"] else None
        return {"id": "back", "verb": "undo", "part": part, "to_revision": int(now["metadata"]["annotations"]["deployment.kubernetes.io/revision"]),
                "words": f"Put {name(part)} back to how it was before the fix" if verb == "undo" else f"Put the memory limit of {name(part)} back"}
    if verb == "processor":
        was = bench.node(f'cat "$(find /sys/fs/cgroup -type d -name "*{bench.box(part)}*" | head -1)/cpu.max"').strip()
        return {"id": "back", "verb": "processor", "part": part, "share": was, "words": f"Put the brake back on the processor of {name(part)}"}
    return None


def do(bench, r: dict) -> None:
    """Carry it out, and wait until it stands. Raises if it doesn't; it may have gone in all the same (way_back)."""
    sh, verb = bench.sh, checked(r)["verb"]
    if verb == "restart":
        for p in r["parts"]:
            sh(f"kubectl rollout restart deploy/{p}")
        for p in r["parts"]:
            sh(f"kubectl rollout status deploy/{p} --timeout=240s")
        return
    part = r["part"]
    wait = f"kubectl rollout status deploy/{part} --timeout=120s"
    if verb == "undo":
        to = f" --to-revision={int(r['to_revision'])}" if "to_revision" in r else ""
        sh(f"kubectl rollout undo deploy/{part}{to} && {wait}")
    elif verb == "scale":
        sh(f"kubectl scale deploy/{part} --replicas={r['n']} && {wait}")
    elif verb == "memory":
        now = json.loads(sh(f"kubectl get deploy/{part} -o json"))["spec"]["template"]["spec"]["containers"][0].get("resources", {}).get("limits", {}).get("memory", "")
        if not now.endswith("Mi"):
            raise RuntimeError(f"{name(part)} has no memory limit in MB: {now!r}")
        sh(f"kubectl set resources deploy/{part} --limits=memory={2 * int(now[:-2])}Mi && {wait}")
    elif verb == "processor":
        bench.processor(part, r.get("share", FREE))
    elif verb == "open":
        ends = [bench.pod(p)["podIP"] for p in (part, r["to"])]
        rules = [line.replace("-A ", "-D ", 1) for line in bench.node("iptables -S FORWARD").splitlines()
                 if line.startswith("-A") and line.endswith("-j DROP") and any(f"{ip}/32" in line for ip in ends)]
        if not rules:
            raise RuntimeError("no rule blocks this line")
        for rule in rules:
            bench.node(f"iptables {rule}")
    else:
        bench.network(part, "tc qdisc del dev eth0 root")
