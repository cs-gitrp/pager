"""What changed in the cluster shortly before: read from the history Kubernetes keeps of every deployment. Reading only."""
from __future__ import annotations
import json
from datetime import datetime

from .hush import kept
from .words import NAMES, name

REVISION = "deployment.kubernetes.io/revision"


def when(text: str) -> int:
    return int(datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp())


def difference(old: dict, new: dict) -> dict:
    """The fields of a container that are not as they were, with their new values. A setting that was taken away carries the word Kubernetes wants for that."""
    out = {k: new.get(k) for k in ("image", "resources", "command", "args") if new.get(k) != old.get(k)}
    was = {e["name"]: e for e in old.get("env", [])}
    gone = was.keys() - {e["name"] for e in new.get("env", [])}
    if env := [*(e for e in new.get("env", []) if was.get(e["name"]) != e), *({"name": n, "$patch": "delete"} for n in sorted(gone))]:
        out["env"] = env
    return out


def words(part: str, old: dict, new: dict, diff: dict) -> tuple[str, str]:
    """What a person would call it, and the numbers."""
    if "image" in diff:
        was, now = (c["image"].rsplit(":", 1)[-1].split("-")[0] for c in (old, new))
        return f"release {now} of {name(part)}", f"{was} to {now}"
    if "resources" in diff:
        was, now = (c.get("resources", {}).get("limits", {}) for c in (old, new))
        for what, called in (("memory", "memory"), ("cpu", "processor")):
            if was.get(what) != now.get(what):
                return f"the new {called} limit of {name(part)}", f"{plain(was.get(what))} to {plain(now.get(what))}"
    return f"the new setting of {name(part)}", ""


def plain(amount: str | None) -> str:
    return "none" if amount is None else amount.replace("Mi", " MB").replace("Gi", " GB")


def changes(deployments: dict, replicasets: dict, since: float) -> list[dict]:
    """The last change of each part after `since`, oldest first: [{part, at, revision, words, patch}]. patch = what to put on a copy to make the same change there.
    None if that would tell a key or a password: then `kept` names the settings, the change can't be tried on a copy, and it can still be undone in the real shop."""
    out = []
    for d in deployments["items"]:
        part = d["metadata"]["name"]
        if part not in NAMES:
            continue
        sets = sorted((r for r in replicasets["items"] if any(o.get("uid") == d["metadata"]["uid"] for o in r["metadata"].get("ownerReferences", []))),
                      key=lambda r: int(r["metadata"]["annotations"][REVISION]))
        if len(sets) < 2:
            continue
        old, new = (s["spec"]["template"]["spec"]["containers"][0] for s in sets[-2:])
        now = int(sets[-1]["metadata"]["annotations"][REVISION])
        # The set's own birthday is when the change went out, unless it's an older one that was taken back into use. Then the deployment's last progress says it.
        at = when(sets[-1]["metadata"]["creationTimestamp"])
        if at < since:
            at = max((when(c["lastUpdateTime"]) for c in d["status"].get("conditions", []) if c["type"] == "Progressing"), default=at)
        if at >= since and (diff := difference(old, new)):
            secret = kept(diff)
            out.append({"part": part, "at": at, "revision": now, **dict(zip(("words", "detail"), words(part, old, new, diff), strict=True)),
                        "patch": None if secret else {"container": new["name"], "fields": diff}, **({"kept": secret} if secret else {})})
    return sorted(out, key=lambda c: c["at"])


def versions(sh) -> dict[str, str]:
    """{part: the image it runs}"""
    return {d["metadata"]["name"]: d["spec"]["template"]["spec"]["containers"][0]["image"] for d in json.loads(sh("kubectl get deployments -o json"))["items"] if d["metadata"]["name"] in NAMES}


def seen(sh, since: float) -> list[dict]:
    return changes(json.loads(sh("kubectl get deployments -o json")), json.loads(sh("kubectl get replicasets -o json")), since)
