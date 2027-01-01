"""Pager at work, with nobody beside it:   python -m pager_oncall.pager --copies 11

Listens to the real shop, the investigator and the copies, gives the orders, and ends with one question or with a plain "I can't say". It has no key to the real shop."""
from __future__ import annotations
import argparse
import json
import os
import time

from .page import page
from .plan import Case
from .wire import here

LIMIT = 140 * 60                # shorter than the shop waits for the proof (production.PATIENCE), or nobody would hear the question


def message(case: Case) -> dict:
    """What everybody gets to hear, as it is now. A copy: the case goes on writing in its own lists, and what was said last must not change with them, or an order is never sent."""
    return json.loads(json.dumps({"state": case.told(), "orders": case.orders}))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--copies", type=int, required=True)
    a = p.parse_args()
    run = os.environ["GITHUB_RUN_ID"]
    wire, case, told, end, done = here("pager", run), Case(run, a.copies), None, time.time() + LIMIT, False
    while not done:
        heard = wire.hear()
        done = case.look(heard.get("production", {}), heard.get("detective", {}), {w: f for w, f in heard.items() if w.startswith("copy-")})
        if not done and time.time() > end:
            done = case.stop("it ran out of time")
        now = message(case)
        if now != told and wire.say(**now):
            told = now
            print(time.strftime("%H:%M:%S"), case.phase, [f"{s['id']} {s.get('verdict', '-')} {s.get('distance', '')}" for s in case.suspects], [f"{f['id']}={f['result']}" for f in case.fixes], flush=True)
        if not done:
            time.sleep(15)
    for _ in range(5):                                           # the question must arrive
        if told == now or wire.say(**now):
            break
        time.sleep(20)
    with open(os.environ.get("GITHUB_OUTPUT", os.devnull), "a", encoding="utf8") as f:
        f.write(f"ask={'yes' if case.phase == 'asking' else 'no'}\n")
    with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a", encoding="utf8") as f:
        f.write(page(case.told()))
    print("the question:" if case.plan else "no question:", case.plan or case.why)


if __name__ == "__main__":
    main()
