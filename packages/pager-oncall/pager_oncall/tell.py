"""Tells the others what the investigator is doing, from the files it leaves behind:   python -m pager_oncall.tell OUT_DIR --model NAME

A program of its own, because the investigator's has no key that can write. It reads the evidence file (every question and answer, pager_holmes.wrap) and passes on the questions, never the answers.
"""
from __future__ import annotations
import argparse
import json
import time
from pathlib import Path

from .wire import here


def questions(path: Path) -> list[dict]:
    out = []
    for line in path.read_text(encoding="utf8").splitlines() if path.exists() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue                                             # half a line: the rest comes next time
        if "asked" in row:
            out.append({"n": row["n"], "tool": row["tool"], "asked": json.dumps(row["asked"], ensure_ascii=False)[:400], "went": row.get("status") or ("crashed" if "crashed" in row else "refused"),
                        "seconds": row.get("seconds")})
    return out


def look(folder: Path, model: str) -> dict:
    state = {"model": model, "asked": questions(folder / "evidence.jsonl")}
    if (folder / "answer.json").exists():
        return state | {"phase": "answered", "answer": json.loads((folder / "answer.json").read_text(encoding="utf8"))}
    if (folder / "failed").exists():
        return state | {"phase": "failed", "why": (folder / "failed").read_text(encoding="utf8").strip()[-300:]}
    return state | {"phase": next((p for p in ("reading", "opening", "ready") if (folder / p).exists()), "loading")}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path); p.add_argument("--model", required=True)
    a = p.parse_args()
    wire, told, spoke = here("detective"), None, 0.0
    while True:
        now = look(a.folder, a.model)
        over = now["phase"] in ("answered", "failed")
        if now != told and (over or not told or now["phase"] != told["phase"] or time.time() - spoke > 90) and wire.say(state=now | {"at": round(time.time())}):
            told, spoke = now, time.time()
            if over:
                return
        time.sleep(5)


if __name__ == "__main__":
    main()
