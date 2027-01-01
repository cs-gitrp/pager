"""Where the minutes of a live run go, read from its own diary.   python docs/proof/stages.py OUT.json RUN [RUN ...]

Every machine of a run writes what it does into a git ref (pager_oncall/wire.py); each commit carries the second it was made. Nothing here is estimated. GitHub says how long each machine was ours."""
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from itertools import pairwise
from pathlib import Path

REPO = "cs-gitrp/pager"
STEPS = ("the shop breaks", "the alert", "the first copy is ready", "the cause is proven", "the last fix is tried", "the question", "the answer")


def stages(run: str, folder: Path) -> dict:
    git = lambda *a: subprocess.run(["git", "-C", str(folder), *a], capture_output=True, check=True, encoding="utf8").stdout
    git("fetch", "-q", f"https://github.com/{REPO}", f"refs/live/{run}/*:refs/live/{run}/*")
    whole = lambda who, name="state": json.loads(git("show", f"refs/live/{run}/{who}:{name}.json"))
    shop, pager = whole("production"), whole("pager")
    copies = [r.rsplit("/", 1)[1] for r in git("for-each-ref", "--format=%(refname)", f"refs/live/{run}/copy-*").split()]
    log = {what: at for at, what, *_ in reversed(pager["log"])}                                 # the first time each was noted
    shops = {what: at for at, what in reversed(shop["log"])}
    ready = []
    for c in copies:                                                                              # a copy doesn't write down when it was ready; its diary does
        for sha in git("rev-list", "--reverse", f"refs/live/{run}/{c}").split():
            if json.loads(git("show", f"{sha}:state.json"))["phase"] in ("ready", "breaking", "left alone"):
                ready.append(int(re.sub(r"\D", "", git("log", "-1", "--format=%s", sha).split()[-1])))
                break
    tried = [at for c in copies for what, at in whole(c)["done"].items() if ":" in what]
    at = dict(zip(STEPS, (whole("production", "opened")["at"], shop.get("alert", {}).get("at"), min(ready, default=None), log.get("fixing"), max(tried, default=None), log.get("asking"), shops.get("applying") or shops.get("refused")), strict=True))
    jobs = json.loads(subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{run}/jobs?per_page=100"], capture_output=True, check=True, encoding="utf8").stdout)["jobs"]
    second = lambda text: datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    spent: dict[str, float] = {}
    for j in jobs:
        if j["name"] != "may-i" and j["conclusion"] != "skipped":                                 # waiting for a person takes no machine
            name = j["name"].split(" ")[0]
            spent[name] = spent.get(name, 0) + (second(j["completed_at"]) - second(j["started_at"])) / 60
    zero = at["the shop breaks"]
    known = [(s, at[s]) for s in STEPS if at[s]]
    return {"minutes after it broke": {s: round((t - zero) / 60, 1) for s, t in known}, "the investigator answers": round((log["named"] - zero) / 60, 1) if "named" in log else None,
            "stage": {f"{a} to {b}": round((v - u) / 60, 1) for (a, u), (b, v) in pairwise(known)}, "how it ended": shop["phase"], "pager": pager["phase"], "machine minutes": {k: round(v) for k, v in spent.items()} | {"all": round(sum(spent.values()))}}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        subprocess.run(["git", "init", "-q", "--bare", d], check=True)
        out = {run: stages(run, Path(d)) for run in sys.argv[2:]}
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")
    print(json.dumps(out, indent=1))
