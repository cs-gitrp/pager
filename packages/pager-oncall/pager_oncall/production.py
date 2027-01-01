"""The shop that plays the real one.   python -m pager_oncall.production --outage surprise --out recording

It sells, two harmless changes and one outage arrive, an alert rule wakes Pager, and the shop stays broken until a person says Yes. This is the one gate (TRD 9.4):
nothing but this program can change the real shop, and it changes it only if all of these hold:
  * the plan was made about this very shop, its cause was proven on a copy, and the fix is on the closed list and healed a copy;
  * a reviewer of GitHub's protected environment `production` approved this very plan: the approval carries the plan's fingerprint. No job, and so no model, can give it;
  * the shop is still broken and nothing in the suspected part changed since.
Then it watches for seven minutes. If the shop doesn't heal, it puts back what it changed, also when the fix got stuck half-way.
"""
from __future__ import annotations
import argparse
import json
import os
import secrets
import sys
import time
import traceback
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

from pager_bench import run as bench
from pager_holmes.alert import alert as rule
from pager_proof.fixed import outcome

from . import changes, measure, outages, remedies
from .plan import fingerprint
from .wire import Teller, here

CALM = 8                               # minutes of calm to compare with
WATCH, PATIENCE, ANSWER = 7, 150, 100  # minutes after a fix; to wait for the proof; and, once the question stands, for the answer
GATE = "production"


class Shop:
    def __init__(self, wanted: str, out: Path, run: str):
        self.out, self.run, self.name = out, run, outages.pick(wanted)
        self.seal, self.letter = outages.seal(self.name)
        self.wire = here("production", run)
        self.state: dict[str, Any] = {"phase": "opening", "started": round(time.time()), "shop": secrets.token_hex(8), "chosen": self.name if wanted in outages.OUTAGES else None, "seal": self.seal, "log": []}
        self.extra: dict[str, Any] = {}
        self.arrived: int | None = None
        self.teller = Teller(self.wire, self.snap, 60)
        self.teller.start()

    def mark(self, phase: str | None = None, **more):
        now = round(time.time())
        if phase:
            self.state["phase"] = phase
            self.state["log"] = [*self.state["log"], [now, phase]]
            bench.say("phase:", phase)
        self.state = {**self.state, **more}
        self.teller.now()

    def snap(self) -> dict:
        """What everybody else gets to see. If the numbers can't be read just now, the words still go out, with the numbers of a minute ago."""
        if start := self.state.get("selling"):
            now = round(time.time())
            at = self.state.get("began")
            try:
                self.extra["picture"] = measure.picture(measure.raw(bench, start, now), start, now, at or now)
                if at:
                    self.extra["window"] = self.window(at, now)
            except Exception as e:                               # noqa: BLE001
                print("no numbers:", str(e)[-300:], flush=True)
        return {"state": {**self.state, "sent": round(time.time())}, **self.extra}      # sent: so that the page can tell a shop that is quiet from one that is gone

    def window(self, at: int, now: int, most=14) -> dict:
        trouble = min(most, (now - 20 - at) // 60)
        return {"at": at, "minutes": bench.minutes(at, CALM, trouble, blanks=99)} if trouble > 0 else {"at": at, "minutes": {}}

    # ---- the day

    def open(self):
        bench.build(int(self.run) % 100_000, outages.shelf(self.run))
        bench.selling()
        self.mark("warming"); time.sleep(240)
        start = round(time.time())
        start += -start % measure.STEP
        self.mark("selling", selling=start)
        def bad():
            self.arrived = round(time.time())                    # stays on this machine until the seal is opened
            outages.arrive(bench, self.name, self.run)
        for minute, what in sorted([(outages.OUTAGE_AT, bad), *outages.beside(bench, self.name, self.run)], key=lambda x: x[0]):
            time.sleep(max(0, start + 60 * minute - time.time()))
            what()

    def woken(self, limit=12) -> bool:
        """The alert rule, every 15 seconds, as a monitor would ask it."""
        start, end = self.state["selling"], time.time() + 60 * limit
        where = {"prometheus": bench.PROM, "since": start}
        while time.time() < end:
            now = round(time.time())
            if text := rule(where | {"now": now}):
                raw = measure.raw(bench, start, now)
                # What normal is, nobody tells us: the eight minutes the rule itself uses. Then the second in which customers began to feel it.
                calm = start + 60 * CALM
                at = measure.began(measure.picture(raw, start, now - now % measure.STEP, calm), calm) or now - 120
                self.mark("alert", alert={"at": now, "text": text}, began=at)
                return True
            time.sleep(15)
        return False

    def record(self):
        """Everything there is to read, as it is now, for whoever investigates."""
        time.sleep(max(0, self.state["began"] + 60 * 4 - time.time()))
        self.out.mkdir(parents=True, exist_ok=True)
        start, at = self.state["selling"], self.state["began"]
        kube = json.loads(bench.sh("kubectl version -o json"))["serverVersion"]["gitVersion"]
        end = bench.cluster(self.out)
        found = changes.seen(bench.sh, start)
        bench.pack(self.out)
        bench.sh("kubectl scale deploy/loki deploy/tempo --replicas=1")
        (self.out / "manifest.json").write_text(json.dumps({"shop": bench.SHOP, "chart": bench.CHART, "start": start, "end": end, "kubernetes": kube}))
        (self.out / "alert.txt").write_text(self.state["alert"]["text"], encoding="utf8")
        (self.out / "changes.json").write_text(json.dumps([{"part": c["part"], "words": c["words"]} for c in found]), encoding="utf8")
        self.mark("recorded", versions=changes.versions(bench.sh), changes=found, usual=self.usual(start, at), recorded=end)

    def usual(self, start: int, at: int) -> dict:
        """What each part normally uses, and its typical call before and since: to fit how hard an experiment breaks a copy."""
        from statistics import median
        raw, mid = measure.raw(bench, start, round(time.time())), lambda v: median(v) if v else None
        part = lambda name, p, calm: mid([v for t, v in raw.get(name, {}).get(p, {}).items() if (t <= at) == calm])
        return {p: {"memory": part("memory", p, True), "cpu": part("cpu", p, True), "p50": [part("p50", p, True), part("p50", p, False)]} for p in measure.PARTS}

    # ---- the gate

    def heard(self) -> dict:
        """What Pager says about this shop. What it said about another one is not for us."""
        state = self.wire.hear("pager").get("pager", {}).get("state", {})
        return state if state.get("shop") == self.state["shop"] else {}

    def answered(self) -> tuple[str, dict, dict] | None:
        """(approved | rejected, the plan, the review), once a person has answered. Nobody's word counts but the reviewers'."""
        plan = self.heard().get("plan")
        if not plan:
            return None
        ask = urllib.request.Request(f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{self.run}/approvals",
                                     headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(ask, timeout=30) as r:
            reviews = [v for v in json.load(r) if any(e["name"] == GATE for e in v["environments"])]
        return (reviews[0]["state"], plan, {"by": reviews[0]["user"]["login"], "said": reviews[0].get("comment") or ""}) if reviews else None

    def allowed(self, plan: dict, said: str) -> dict:
        """The fix the person said Yes to. Raises with a plain reason if it may not be done."""
        words = said.split()
        if len(words) != 3 or words[0] != "yes" or words[2] != plan["fingerprint"] or fingerprint(plan) != plan["fingerprint"]:
            raise PermissionError("the answer doesn't belong to this plan")
        if plan.get("shop") != self.state["shop"]:
            raise PermissionError("the plan was made for another shop")
        fix = next((f for f in plan["fixes"] if f["id"] == words[1]), None)
        if not fix or not fix["remedy"] or fix["result"] is None:
            raise PermissionError("this fix was never tried on a copy")
        if fix["result"] != "helped":
            raise PermissionError("this fix didn't heal the copy")
        if not plan["cause"]["proven"]:
            raise PermissionError("the cause isn't proven")
        remedies.checked(fix["remedy"])
        part = plan["cause"]["part"]
        then, now = ({c["part"]: c["revision"] for c in found}.get(part) for found in (self.state["changes"], changes.seen(bench.sh, self.state["selling"])))
        # Without a change of this very part in our own list, "undo" would take back another one, maybe an innocent release.
        if fix["remedy"].get("only") or (fix["remedy"]["verb"] == "undo" and not (plan["cause"]["named"] and then and fix["remedy"]["part"] == part)):
            raise PermissionError("there is no such change in this shop to take back")
        if then != now:
            raise PermissionError("somebody changed this part in the meantime")
        return fix

    def judged(self, fix_at: int) -> dict:
        at = self.state["began"]
        total = round((time.time() - 20 - at) // 60)
        return outcome(bench.minutes(at, CALM, total, blanks=999), round((fix_at - at) / 60))

    def still_broken(self) -> bool:
        at = self.state["began"]
        total = (round(time.time()) - 20 - at) // 60
        return outcome(bench.minutes(at, CALM, total, blanks=999), max(1, total - 4))["result"] != "healed"

    @staticmethod
    def patient(read, minutes=5):
        """What `read` says, asked again for some minutes if it can't be read just now; then nothing."""
        for again in range(3 * minutes, -1, -1):
            try:
                return read()
            except Exception as e:                               # noqa: BLE001 - one lost measurement must not decide what happens to the shop
                print("couldn't measure:", str(e)[-300:], flush=True)
                time.sleep(20 if again else 0)
        return None

    def wait_and_apply(self):
        end, answer, asked = time.time() + 60 * PATIENCE, None, False
        while time.time() < end and not answer:
            time.sleep(15)
            pager = self.heard()
            if pager.get("plan") and not asked:
                end, asked = time.time() + 60 * ANSWER, True    # whoever is asked has the same time, however long the proof took
            if pager.get("phase") == "stopped":                 # no proof, no question: the shop stays as it is, for a person
                self.mark("handed over"); time.sleep(120)
                return
            try:
                answer = self.answered()
            except OSError as e:
                print("couldn't ask for the answer:", e, flush=True)
        if not answer:
            self.mark("nobody answered")
            return
        verdict, plan, review = answer
        if verdict != "approved":
            self.mark("refused", answer=review); time.sleep(90)
            return
        broken = self.patient(self.still_broken)
        if broken is None:
            self.mark("not allowed", answer=review, why="the shop couldn't be measured, so nobody would see what the fix does"); time.sleep(60)
            return
        if not broken:
            self.mark("healed by itself", answer=review); time.sleep(60)
            return
        try:
            fix = self.allowed(plan, review["said"])
        except (PermissionError, ValueError) as e:
            self.mark("not allowed", answer=review, why=str(e)); time.sleep(60)
            return
        self.mark("applying", answer=review, fix={"id": fix["id"], "words": fix["remedy"]["words"]})
        fix_at, back, went = round(time.time()), None, "done"
        try:
            back = remedies.way_back(bench, fix["remedy"])      # first: if the fix gets stuck, this is what takes it out again
            remedies.do(bench, fix["remedy"])
        except Exception as e:                                  # noqa: BLE001 - a fix that can't be carried out is an answer too
            went = "could not be carried out: " + str(e)[-300:]
        self.mark("watching", fix={**self.state["fix"], "at": fix_at, "took": round(time.time() - fix_at, 1), "went": went, "back": back and back["words"]})
        time.sleep(max(0, fix_at + 60 * WATCH + 25 - time.time()))
        result = self.patient(lambda: self.judged(fix_at)) or {"result": "void", "why": "the shop couldn't be measured after the fix"}       # not seen to heal counts as not healed
        if result["result"] == "healed":
            self.mark("healed", outcome=result)
        elif not back:
            self.mark("didn't help", outcome=result)
        else:
            self.mark("undoing", outcome=result)
            try:
                remedies.do(bench, back)
            except Exception as e:                               # noqa: BLE001 - it names the exact state to go back to, so saying it twice does no harm
                print("the way back didn't finish, once more:", str(e)[-300:], flush=True)
                try:
                    remedies.do(bench, back)
                except Exception as e2:
                    raise RuntimeError("the fix didn't help, and putting it back didn't finish either: " + str(e2)[-200:]) from e2
            self.mark("undone", undone=round(time.time())); time.sleep(240)
        time.sleep(90)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--outage", default="surprise"); p.add_argument("--out", type=Path, default=Path("recording"))
    a = p.parse_args()
    shop = Shop(a.outage, a.out, os.environ["GITHUB_RUN_ID"])
    try:
        shop.open()
        if shop.woken():
            shop.record()
            Path(f"{a.out}.ready").touch()                       # the next step sends it to the investigator
            shop.wait_and_apply()
        else:
            shop.mark("nobody woken")
    except Exception as e:                                       # noqa: BLE001 - say so on the screen, then fail the job
        traceback.print_exc()
        shop.mark("the machine failed", why=str(e)[-300:])
    finally:
        shop.extra["opened"] = {"letter": shop.letter, "at": shop.arrived}     # the seal: everybody can now check what was sealed at the start
        shop.state["ended"] = round(time.time())
        shop.teller.finish()
        print(datetime.now(), "done", flush=True)
    sys.exit(1 if shop.state["phase"] == "the machine failed" else 0)


if __name__ == "__main__":
    main()
