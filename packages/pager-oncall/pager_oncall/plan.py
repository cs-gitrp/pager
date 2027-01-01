"""What Pager decides, without touching anything: pure functions and one book of the case. The loop that feeds it is pager.py.

The order of things: what changed just before is put on copies at once, while the investigator still reads. What the investigator suspects joins them. A suspect whose copy fails
like the real shop, clearly more so than every other, and at the accused part itself too, is the cause; taken away again, its copy must heal. Then the fixes are tried on copies broken by that cause, and one question is asked.
A change that really happened and is proven needs no second opinion: customers are waiting, so Pager asks at once, and says that the investigator hasn't answered yet.
"""
from __future__ import annotations
import hashlib
import json
import re
import time
from typing import Any

from pager_proof.fixed import outcome

from . import experiments, remedies
from .alike import unlike
from .compare import LEAST, compare, length, verdicts
from .words import name

MOST = 3                       # suspects from each side
TROUBLE, BEFORE, AFTER = 8, 4, 8      # minutes: of a broken copy to compare; of trouble before a fix; after it
SILENT, SLOW = 15 * 60, 30 * 60       # seconds: a copy that has an order and says nothing for so long is lost, and so is one that isn't ready by then. After SLOW nobody waits for one that never spoke
STUCK = 25 * 60                       # seconds: one order takes 17 minutes at most. A copy still at it after so long hangs, however often it says that it is there
THINK = 100 * 60                      # seconds after the recording: an investigator that hasn't answered by then doesn't any more (its own limit is 80 minutes)
SPARE, FEW = 3, 1              # copies kept free for what the investigator may still name; once the cause is sure, the fixes need them more
RESULT = {"healed": "helped", "worse": "worse", "no change": "nothing", "better, not well": "nothing", "void": None}


def fingerprint(plan: dict) -> str:
    """Of everything a Yes would allow: the run, the very shop, the cause, each fix and what it did. Change a letter and the Yes is void."""
    return hashlib.sha256(json.dumps({k: plan[k] for k in ("run", "shop", "cause", "fixes", "recommended")}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


EVIDENCE = {"logs": (r"\blogs?\b", r"loki|logs?(_|$)"), "traces": (r"\btraces?\b|\bspans?\b", r"tempo|traces?(_|$)")}


def unopened(mind: dict) -> list[str]:
    """What the investigator quotes as evidence and never opened. It needs no judgement: its words are beside the list of what it asked for."""
    answer = mind.get("answer") or {}
    said = " ".join([str(s.get("why") or "") for s in answer.get("suspects", [])] + [str(answer.get("report") or "")]).lower()
    asked = [q["tool"] for q in mind.get("asked", []) if q.get("went") == "success"]
    return [what for what, (words, tool) in EVIDENCE.items() if re.search(words, said) and not any(re.search(tool, t) for t in asked)]


def cost(fix: dict) -> tuple:
    """Which of the fixes that helped is asked for: the lowest. First what customers lose on the way, then whether it takes the cause away, and only then how fast it is.
    A way round that heals a minute sooner leaves the cause in the shop, and it comes back."""
    h = fix.get("hurt") or {}
    lost = {"shut": 1000, "errors": 100}.get(h.get("signal", ""), 0) * (h.get("minutes") or h.get("value") or 0)
    return round(lost), fix["id"] != "undo", (fix.get("backAfter") or 0) + (1 if h.get("signal") == "slowness" else 0)


class Case:
    def __init__(self, run: str, expected: int = 0):
        self.expected, self.v = expected, verdicts({})           # how many copies were sent for
        self.run, self.taken, self.phase, self.why = run, False, "waiting", ""
        self.suspects: list[dict] = []
        self.orders: dict[str, list[dict]] = {}
        self.found: dict[str, list[dict]] = {}
        self.fixes: list[dict] = []
        self.lost: set[str] = set()
        self.log: list[list] = []
        self.control: dict[str, Any] | None = None
        self.cause: dict[str, Any] | None = None
        self.plan: dict[str, Any] | None = None
        self.unopened: list[str] = []
        self.usual: dict = {}
        self.unlike: dict[str, list] = {}                        # copies that weren't like the shop to begin with
        self.alike: set[str] = set()                             # those that were. Asked once, at their first result
        self.shop: str | None = None                             # which shop this is about: a word it made up for itself
        self.now, self.began = 0.0, 0.0
        self.given: dict[str, float] = {}                        # when each copy got its last order

    # ---- small things

    def note(self, what: str, **more):
        self.log.append([round(time.time()), what, more] if more else [round(time.time()), what])

    def suspect(self, by: str, experiment: dict | None, **more):
        same = experiment and next((s for s in self.suspects if s["experiment"] and experiments.key(s["experiment"]) == experiments.key(experiment)), None)
        if same:
            same["by"] = sorted({*same["by"], by})
            same.update(more)
            return
        words = experiment["words"] if experiment else more.get("words") or f"{name(more['said']['part'] or 'something')}: {more['said']['what']}"
        self.suspects.append({"id": f"s{len(self.suspects) + 1}", "by": [by], "experiment": experiment, **more, "words": words})

    def free(self, copies: dict) -> list[str]:
        out = [c for c in sorted(copies, key=lambda c: (len(c), c)) if c not in self.orders and c not in self.lost and copies[c].get("state", {}).get("phase") == "ready"]
        control = self.control or {}
        alone = control.get("copy")                              # the one that was left alone is as good as new
        return [*out, alone] if alone and control.get("calm") and len(self.orders[alone]) == 1 and alone not in self.lost else out

    def give(self, copy: str, *orders: dict):
        self.orders.setdefault(copy, []).extend(orders)
        self.given[copy] = self.now

    # ---- one look at everything

    def look(self, production: dict, detective: dict, copies: dict, now: float | None = None) -> bool:
        """Takes in what everybody said, gives orders. True when there is nothing more to do."""
        now = self.now = now or time.time()
        self.began = self.began or now
        shop, mind = production.get("state", {}), detective.get("state", {})
        real = production.get("window", {}).get("minutes") or {}
        self.usual, self.shop = shop.get("usual") or {}, self.shop or shop.get("shop")
        if self.phase == "waiting" and "changes" in shop:
            before = [c for c in shop["changes"] if c["at"] <= shop["began"] + 60]
            for c in sorted(before, key=lambda c: -c["at"])[:MOST]:
                e, why = experiments.change(c)
                self.suspect("changed", e, words=c["words"], changed=c["at"], detail=c.get("detail", ""), **({"why": why} if why else {}))
            self.phase = "breaking"
            self.note("changed", n=len(before))
        gone = now - shop.get("recorded", now) > THINK
        if not self.taken and "changes" in shop and (gone or mind.get("phase") in ("answered", "failed")):
            self.taken = True
            for said in (mind.get("answer") or {}).get("suspects", [])[:MOST]:
                e, why = experiments.checked(said.get("experiment") or {}, shop["changes"], shop.get("usual", {}), said.get("part"))
                self.suspect("investigator", e, said={k: said.get(k) for k in ("part", "what", "why")}, **({"why": why} if why else {}))
            self.unopened = unopened(mind)
            self.note("named" if mind.get("phase") == "answered" else "no investigator", n=len((mind.get("answer") or {}).get("suspects", [])))
        for c, files in copies.items():
            state = files.get("state", {})
            late = state.get("phase") in ("opening", "warming") and now - state.get("started", now) > SLOW
            given = self.given.get(c, now)
            quiet = late or state.get("phase") == "lost" or (self.busy(c, files) and (now - max(state.get("sent", 0), given) > SILENT or now - max([given, *state.get("done", {}).values()]) > STUCK))
            first = next((v for k, v in files.items() if k.startswith("result-")), None)
            # Too few minutes of trouble to compare: after two of them, two troubles can look the same. (A copy broken to try a fix on needs fewer.)
            short = any(v["went"] == "done" and length(v["minutes"]) < LEAST for k, v in files.items() if re.fullmatch(r"result-(s\d+-\d+|alone)", k))
            if c not in self.lost | self.alike and not quiet and not short and length(real) >= LEAST and first:
                if other := unlike(real, first["minutes"], shop.get("versions"), state.get("versions"), [x["part"] for x in shop.get("changes", [])]):
                    self.unlike[c] = other
                else:
                    self.alike.add(c)
            if c not in self.lost and (quiet or short or c in self.unlike):
                self.lost.add(c)
                self.note("copy unlike" if c in self.unlike else "copy too short" if short else "copy lost", copy=c)
                for s in self.suspects:
                    s["copies"] = [x for x in s.get("copies", []) if x != c or (c not in self.unlike and not short and self.result(copies, c, f"{s['id']}-"))]
                for f in self.fixes:
                    if f.get("copy") == c and f["result"] is None:
                        f["copy"] = None
                if self.control and self.control["copy"] == c and "calm" not in self.control:
                    self.control = None
        self.break_copies(copies)
        self.compare_copies(real, copies)
        self.try_fixes(real, copies, shop)
        return self.finish(copies)

    def busy(self, copy: str, files: dict) -> bool:
        return any(o["id"] not in files.get("state", {}).get("done", {}) for o in self.orders.get(copy, []))

    def result(self, copies: dict, copy: str, start: str) -> dict | None:
        return next((v for k, v in copies.get(copy, {}).items() if k.startswith(f"result-{start}")), None)

    def break_copies(self, copies: dict):
        for s in self.suspects:
            wanted = 0 if not s["experiment"] else 2 if s.get("verdict") == "close" else 1
            while len(s.setdefault("copies", [])) < wanted and (free := self.free(copies)):
                s["copies"].append(free[0])
                self.give(free[0], {"id": f"{s['id']}-{len(s['copies'])}", "do": "break", "experiment": s["experiment"], "minutes": TROUBLE})
        waiting = any(s["experiment"] and not s["copies"] for s in self.suspects)
        if self.control is None and not waiting and any(s["copies"] for s in self.suspects) and (free := self.free(copies)):
            self.control = {"copy": free[0]}
            self.give(free[0], {"id": "alone", "do": "nothing", "minutes": TROUBLE})

    def compare_copies(self, real: dict, copies: dict):
        if length(real) < LEAST:
            return
        for s in self.suspects:
            them = []
            for c in s.get("copies", []):
                if r := self.result(copies, c, f"{s['id']}-"):
                    if r["went"] != "done":
                        s.update(experiment=None, why="the experiment " + r["went"])
                        break
                    them.append({**compare(real, r["minutes"], accused=experiments.parts(s["experiment"])), "copy": c})
            if len(them) > len(self.found.get(s["id"], [])):
                self.found[s["id"]] = them
                self.note("compared", suspect=s["id"])
        if self.control and "calm" not in self.control and (r := self.result(copies, self.control["copy"], "alone")):
            self.control["calm"] = compare(real, r["minutes"])["calm"]
        v = verdicts(self.found)
        for s in self.suspects:
            if s["id"] in v["each"]:
                best = min(self.found[s["id"]], key=lambda c: abs(c["distance"] - v["far"][s["id"]]))
                s.update(verdict=v["each"][s["id"]], distance=v["far"][s["id"]], held=best["held"], of=best["of"], signs=best["signs"], own=best["own"])
        self.v = v
        if v["cause"] != (self.cause or {}).get("id"):
            self.cause = next((s for s in self.suspects if s["id"] == v["cause"]), None)
            self.fixes = []

    def sure(self) -> bool:
        """It happened in the shop, and a copy with it fails the same way: nobody has to be waited for."""
        return bool(self.cause and "changed" in self.cause["by"])

    def others(self) -> bool:
        """The right part, but not that trouble: then what else can go wrong in it is tried, without waiting for anybody to name it. True if there was something new to try."""
        n = len(self.suspects)
        for part in sorted({s["experiment"]["part"] for s in self.suspects if s.get("verdict") == "part" and s["experiment"]}):
            for what in ("processor", "memory"):
                e, _ = experiments.checked({"kind": "limit", "part": part, "what": what}, [], self.usual)
                if e:
                    self.suspect("pager", e)
        if len(self.suspects) > n:
            self.note("same part, other trouble", n=len(self.suspects) - n)
        return len(self.suspects) > n

    def try_fixes(self, real: dict, copies: dict, shop: dict):
        if not self.cause:
            return
        broken = self.result(copies, self.cause["copies"][0], f"{self.cause['id']}-")
        if not self.fixes and broken:                                                # not heard from that copy just now: the next round tries again
            hurt = [s["part"] for s in self.cause.get("signs", []) if s["real"]]
            self.fixes = [{"id": r["id"], "remedy": r, "words": r["words"], "copy": None, "result": None} for r in remedies.tries(self.cause["experiment"], hurt)]
            left = outcome(broken["minutes"], max(1, length(broken["minutes"]) - 4))           # the same copy, left broken: does it heal by itself?
            self.fixes.append({"id": "nothing", "remedy": None, "words": "Do nothing", "copy": self.cause["copies"][0], **self.read(left)})
            proof = self.fixes[0]
            if self.cause["copies"][0] not in self.lost:                            # taking the cause away again, on the very copy that proved it. If that one is gone, another is broken for it below
                proof["copy"] = self.cause["copies"][0]
                self.give(proof["copy"], {"id": f"{self.cause['id']}:undo", "do": "fix", "remedy": proof["remedy"], "minutes": AFTER})
            self.note("fixing", suspect=self.cause["id"])
        for f in self.fixes:                                                        # suspects have had their pick of the free copies already (break_copies)
            if f["copy"] and f["result"] is None and (ill := self.result(copies, f["copy"], f"{self.cause['id']}+{f['id']}")) and (ill["went"] != "done" or outcome(ill["minutes"], 1)["result"] in ("healed", "void")):
                self.lost.add(f["copy"])                                            # it never fell ill, so its health says nothing about the fix
                self.note("copy never ill", copy=f["copy"])
                f["copy"] = None
            free = self.free(copies)
            if f["remedy"] and not f["copy"] and not f.get("void") and f["result"] is None and len(free) > (0 if self.taken or f is self.fixes[0] else FEW if self.sure() else SPARE):
                f["copy"] = free[0]
                self.give(free[0], {"id": f"{self.cause['id']}+{f['id']}", "do": "break", "experiment": self.cause["experiment"], "minutes": BEFORE},
                          {"id": f"{self.cause['id']}:{f['id']}", "do": "fix", "remedy": f["remedy"], "minutes": AFTER})
            if f["remedy"] and f["copy"] and f["result"] is None and (r := self.result(copies, f["copy"], f"{self.cause['id']}:{f['id']}")):
                f.update(self.read(outcome(r["minutes"], max(1, round(r["fix_at"] / 60)))), went=r["went"])

    @staticmethod
    def read(o: dict) -> dict:
        return {"result": RESULT[o["result"]], "backAfter": o.get("back_after"), "hurt": o.get("hurt"), "left": o.get("left"), "void": o["result"] == "void"}

    def finish(self, copies: dict) -> bool:
        if self.phase in ("asking", "stopped"):
            return True
        if not self.taken and not self.sure():
            return False
        alive = [c for c in copies if c not in self.lost]
        # Is there still a copy to be had? If not, we go on with what we have.
        more = any(copies[c].get("state", {}).get("phase") in ("opening", "warming") for c in alive) or bool(self.free(copies)) or (len(copies) < self.expected and self.now - self.began < SLOW)
        open_ = [s for s in self.suspects if s["experiment"] and (len(self.found.get(s["id"], [])) < len(s["copies"]) or (not s["copies"] and more)
                 or (s.get("verdict") == "close" and len(s["copies"]) < 2 and more))]
        if open_:
            self.phase = "breaking"
            return False
        if not self.cause and self.v["why"] == "part" and self.others():
            self.phase = "breaking"
            return False
        if not self.cause and self.unlike and not self.found:
            return self.stop("no copy was like the shop to begin with")
        if not self.cause and not self.found and any(s["experiment"] for s in self.suspects):
            return self.stop("no copy lasted long enough to compare")
        if not self.cause and self.v["why"] == "none" and any(s["experiment"] and s["id"] not in self.found for s in self.suspects):
            return self.stop("not every suspect could be tried on a copy")
        if not self.cause:
            return self.stop({"two": "two causes look the same", "close": "nearly, but not enough", "part": "the right part, but another trouble"}.get(self.v["why"], "none of them fails like the real shop"))
        if not self.fixes:
            return False
        undo = self.fixes[0]
        if undo["result"] is None and not undo.get("void") and (undo["copy"] or more):
            self.phase = "fixing"
            return False
        if undo["result"] is None:
            return self.stop("no copy was left to see whether taking it away heals")
        if undo["result"] != "helped":
            return self.stop("taking it away doesn't heal the copy")
        if self.control and "calm" not in self.control and self.control["copy"] not in self.lost:
            return False
        if self.control and self.control.get("calm") is False:
            return self.stop("the copy that was left alone failed as well")
        if any(f["remedy"] and f["result"] is None and not f.get("void") and (f["copy"] or more) for f in self.fixes):
            self.phase = "fixing"
            return False
        good = [f for f in self.fixes if f["result"] == "helped" and f["remedy"] and not f["remedy"].get("only")]
        nothing = next(f for f in self.fixes if f["id"] == "nothing")
        if nothing["result"] == "helped":
            return self.stop("the copy heals by itself")
        if not good and any(f["remedy"] and not f["remedy"].get("only") and f["result"] is None for f in self.fixes):
            return self.stop("not every fix could be tried on a copy")
        if not good:
            return self.stop("nothing that could be done in the shop heals the copy")
        best = min(good, key=cost)
        c = self.cause
        self.plan = {
            "run": self.run, "shop": self.shop, "recommended": best["id"], "asked": round(time.time()), "heard": self.taken,          # heard: had the investigator answered by then?
            "cause": {"id": c["id"], "part": c["experiment"]["part"], "words": c["experiment"]["words"], "experiment": experiments.key(c["experiment"]), "proven": True,
                      "distance": c["distance"], "lead": self.v["lead"], "held": c["held"], "of": c["of"], "by": c["by"], "own": c["own"],
                      # It happened in the shop, and done to a copy it does the same: then the trouble itself may be named. Otherwise only the part: what the copy got was made up by us.
                      "named": c["experiment"]["kind"] == "change",
                      # Another trouble in the same part can look just like this one (step 2's hard pair). Was one tried? If not, the question says so.
                      "beside": [s["id"] for s in self.suspects if s["id"] in self.found and s is not c and s["experiment"] and s["experiment"]["part"] == c["experiment"]["part"]]},
            "fixes": [{k: f.get(k) for k in ("id", "words", "remedy", "result", "backAfter", "hurt", "copy")} for f in self.fixes],
        }
        self.plan["fingerprint"] = fingerprint(self.plan)
        self.phase = "asking"
        self.note("asking")
        self.home(copies)
        return True

    def stop(self, why: str) -> bool:
        self.phase, self.why = "stopped", why
        self.note("stopped", why=why)
        self.home(None)
        return True

    def home(self, _copies):
        self.orders = {f"copy-{i}": [*self.orders.get(f"copy-{i}", []), {"id": "home", "do": "home"}] for i in range(1, 41)}

    def told(self) -> dict:
        """What the screen and the other machines get to see."""
        show = ("id", "by", "words", "experiment", "said", "why", "changed", "detail", "copies", "verdict", "distance", "held", "of", "signs", "own")
        return {"phase": self.phase, "shop": self.shop, "why": self.why, "log": self.log, "unopened": self.unopened, "unlike": self.unlike, "control": self.control, "cause": self.cause and self.cause["id"], "verdict": self.v, "plan": self.plan,
                "suspects": [{k: s[k] for k in show if k in s} for s in self.suspects],
                "fixes": [{k: f.get(k) for k in ("id", "words", "copy", "result", "backAfter", "hurt", "left", "void")} for f in self.fixes], "lost": sorted(self.lost)}
