"""How many orders wait for Kafka's word?   PYTHONPATH=packages/pager-replay python docs/proof/waiting.py RECORDING OUT.json      (Linux; plays the recording back)

The shop's checkout (3.2.0) writes "Publishing order" when it hands an order to Kafka and "Published order" or "failed to write" when it hears back. The
difference is how many are waiting. In health it falls to 0 many times a minute. Behind F-0008 in docs/product/FINDINGS.md.
"""
import json
import sys
from pathlib import Path

from pager_replay.ask import get
from pager_replay.play import playing

rec = Path(sys.argv[1])
label = json.loads((rec / "label.json").read_text())
start, fix, end = label["at"], label["at"] + label["fix_at"], label["at"] + 14 * 60
if not (rec / "manifest.json").exists():
    (rec / "manifest.json").write_text(json.dumps({"end": end}))
rows = []
with playing(rec, Path("/tmp/pager-play/work")) as where:
    for a in range(start - 540, end, 60):          # a minute at a time, so that no answer is cut off
        ask = {"query": '{service_name="checkout"} |~ "Publish(ing|ed) order|failed to write message"', "start": a * 10**9, "end": (a + 60) * 10**9, "limit": 5000}
        rows += [(int(ts), line) for s in json.loads(get(where["loki"] + "/loki/api/v1/query_range", ask)[1])["data"]["result"] for ts, line in s["values"]]
rows.sort()
waiting, minutes = 0, {}
for ts, line in rows:
    m = minutes.setdefault((ts // 10**9 - fix) // 60, {"orders": 0, "fewest waiting": None})
    if line.startswith("Publishing"):
        waiting += 1; m["orders"] += 1
    else:
        waiting -= 1
        m["fewest waiting"] = waiting if m["fewest waiting"] is None else min(m["fewest waiting"], waiting)
Path(sys.argv[2]).write_text(json.dumps({"run": label["run"], "minutes after the fix": minutes}))
print(label["run"], {k: v["fewest waiting"] for k, v in minutes.items()})
