"""Judge what came back from Kaggle, at home, where the truth is:   python afford_judge.py TRUTH.json FOLDER [OUT.json]

TRUTH.json: {"a": "payment-release", ...}, which letter was which outage. FOLDER: what `push.py pull` brought. The rules: docs/proof/AFFORD.md
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pager-holmes"))
from pager_holmes.valid import count

# the part that was changed, by the names it has in the shop; for a line, both ends
TRUE = {"payment-release": [r"\bpayment"], "payment-link": [r"\bpayment", r"\bcheckout"], "recommendation-memory": [r"\brecommendation"],
        "database-slow": [r"\bastronomy-?db|\bpostgres|\bdatabase"], "quote-release": [r"\bquote"], "quote-cpu": [r"\bquote"]}


def right(suspect: dict, fault: str) -> bool:
    """One thing: its part has to be that one. A line: its part is one end, and the other end is named in what is wrong or why."""
    ways, part = TRUE[fault], suspect.get("part", "")
    if len(ways) == 1:
        return bool(re.search(ways[0], part, re.I))
    words = " ".join((part, suspect.get("what", ""), suspect.get("why", "")))
    return any(re.search(w, part, re.I) for w in ways) and all(re.search(w, words, re.I) for w in ways)


def place(answer: dict | None, fault: str) -> int | None:
    return next((i + 1 for i, s in enumerate((answer or {}).get("suspects", [])[:5]) if right(s, fault)), None)


def judge(truth: dict, folder: Path) -> dict:
    sent, out = json.loads((folder / "result.json").read_text(encoding="utf8")), {}
    for model, m in sent["models"].items():
        rows, total = [], dict.fromkeys(("asked", "valid", "reached", "understood"), 0)
        for i in m.get("investigations", []):
            at, fault = folder / model / f"{i['recording']}-{i['try']}" / "it", truth[i["recording"]]
            r = json.loads((at / "result.json").read_text(encoding="utf8")) if (at / "result.json").exists() else {}
            found = count(at) if (at / "calls.json").exists() and (at / "tools.json").exists() else {}
            for k in total:
                total[k] += found.get(k, 0)
            calls = json.loads((at / "calls.json").read_text(encoding="utf8")) if (at / "calls.json").exists() else []
            broke = sum("out of memory" in line for line in (at / "evidence.jsonl").read_text(encoding="utf8").splitlines()) if (at / "evidence.jsonl").exists() else None      # ours to answer for, not the model's
            rows.append({"outage": fault, "try": i["try"], "answered": bool(r), "place": place(r.get("answer"), fault), "unsure": r.get("answer", {}).get("unsure"), "ran out of": r.get("ran out of"), "our tools crashed": broke,
                         "first": (r.get("answer", {}).get("suspects") or [{}])[0].get("part"), "minutes": round(i["seconds"] / 60, 1), "in": sum(c["in"] for c in calls), "out": sum(c["out"] for c in calls),
                         **{k: v for k, v in found.items() if isinstance(v, int)}})
        n = len(rows)
        out[model] = {"investigations": n, "answered": sum(r["answered"] for r in rows), "right in three": sum((r["place"] or 9) <= 3 for r in rows), "right first": sum(r["place"] == 1 for r in rows),
                      "valid": round(total["valid"] / total["asked"], 3) if total["asked"] else None, "understood": round(total["understood"] / total["reached"], 3) if total["reached"] else None, **total,
                      "an hour": round(n / (m["seconds"] / 3600), 1) if m.get("seconds") else None, "at once": m.get("at once"), "speed": m.get("speed"), "failed": m.get("failed"),
                      "tokens each": [round(sum(r["in"] for r in rows) / n), round(sum(r["out"] for r in rows) / n)] if n else None, "rows": sorted(rows, key=lambda r: (r["outage"], r["try"]))}
    return out


if __name__ == "__main__":
    found = judge(json.loads(Path(sys.argv[1]).read_text()), Path(sys.argv[2]))
    for model, m in found.items():
        print(model, {k: v for k, v in m.items() if k not in ("rows", "speed")})
        for r in m["rows"]:
            print("   ", r)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(found, indent=1), encoding="utf8")
