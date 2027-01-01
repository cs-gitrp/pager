"""The outages that can arrive in the shop that plays the real one, and the harmless changes that arrive beside them (plan step 7).

ONLY production.py reads this, on its own machine. What was done is sealed: the run first shows a fingerprint, and what it stands for only once everything is over (ADR 0011).
Nothing in the cluster tells a bad change from a harmless one: two releases lie on the shelf under plain numbers, and which one has the bug is different in every run.
"""
from __future__ import annotations
import hashlib
import json
import random
import secrets

OUTAGES = {     # id: what a person may choose, in plain words. The strengths are those of plan step 2 (pager_bench.run.STRENGTH)
    "release-payments": "A bad release of card payments", "release-shipping": "A bad release of shipping prices", "memory": "Suggestions gets too little memory",
    "line": "The line to card payments is cut", "database": "The product database turns slow", "processor": "Shipping prices gets too little processor",
}
SERVICE = {"release-payments": "payment", "release-shipping": "quote", "memory": "recommendation", "line": "payment", "database": "astronomy-db", "processor": "quote"}


def shelf(run: str) -> dict:
    """{service: {tag: bug | harmless}}. Every machine of a run builds the same shelf, as if it pulled from the same registry, and nobody is told which is which."""
    rng, out = random.Random(f"shelf {run}"), {}
    for service in ("payment", "quote"):
        kinds = ["bug", "harmless"]
        rng.shuffle(kinds)
        out[service] = dict(zip(("3.2.1", "3.2.2"), kinds, strict=True))
    return out


def pick(wanted: str) -> str:
    return wanted if wanted in OUTAGES else secrets.choice(list(OUTAGES))


def seal(outage: str) -> tuple[str, dict]:
    """(the fingerprint to show at once, what opens it later)."""
    letter = {"outage": outage, "words": OUTAGES[outage], "noise": secrets.token_hex(16)}
    return hashlib.sha256(json.dumps(letter, sort_keys=True).encode()).hexdigest(), letter


def arrive(bench, outage: str, run: str) -> None:
    tag = lambda service, what: next(t for t, w in shelf(run)[service].items() if w == what)
    {
        "release-payments": lambda: bench.release("payment", tag("payment", "bug")),
        "release-shipping": lambda: bench.release("quote", tag("quote", "bug")),
        "memory": lambda: bench.sh(f"kubectl set resources deploy/recommendation --limits=memory={bench.STRENGTH['recommendation-memory']}Mi"),
        "line": bench.link,
        "database": lambda: bench.WAYS["database-slow"][0](bench.STRENGTH["database-slow"]),
        "processor": lambda: bench.processor("quote", f"{bench.STRENGTH['quote-cpu']} 1000000"),
    }[outage]()


SLOTS, OUTAGE_AT = (6, 9, 12.5), 12       # minutes after the shop opened


def beside(bench, outage: str, run: str) -> list:
    """Two harmless changes: [(minute, what to do)], the earliest first. An outage that leaves no trace in the cluster gets a harmless release of the very service it hits:
    otherwise "nothing changed there" would give it away. One of them may come just after the outage: in live runs 1 and 2 the bad change was always the last, and "undo the last one" would have been as good as Pager.
    Never the one at the service that was hit: a new pod there would wash a cut line or a brake on the processor away."""
    tag = lambda service: next(t for t, w in shelf(run)[service].items() if w == "harmless")
    pool = {
        "payment": lambda: bench.release("payment", tag("payment")),
        "quote": lambda: bench.release("quote", tag("quote")),
        "email": lambda: bench.sh("kubectl set resources deploy/email --limits=memory=160Mi && kubectl rollout status deploy/email --timeout=120s"),
    }
    visible = outage in ("release-payments", "release-shipping", "memory")
    first = [] if visible or SERVICE[outage] not in pool else [SERVICE[outage]]
    rest = [s for s in pool if s != SERVICE[outage]]
    random.Random(secrets.token_hex(8)).shuffle(rest)
    chosen, rng = (first + rest)[:2], random.Random(secrets.token_hex(8))
    slots = [rng.choice([s for s in SLOTS if s < OUTAGE_AT])] if first else []
    slots += rng.sample([s for s in SLOTS if s not in slots], 2 - len(slots))
    return sorted(((minute, pool[s]) for minute, s in zip(slots, chosen, strict=True)), key=lambda x: x[0])
