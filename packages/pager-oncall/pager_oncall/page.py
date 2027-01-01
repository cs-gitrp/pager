"""The case as a page of text, for whoever only has GitHub open: it stands on the run's own page, with the exact words that say yes."""
from __future__ import annotations
from typing import Any

from .words import name

WAS = {"same": "its copy fails the same way", "other": "no, its copy fails differently", "part": "the right part, but another trouble", "close": "close, but not enough", "calm": "no, its copy stayed calm"}
DID = {"helped": "healed the copy", "worse": "made it worse", "nothing": "didn't help"}


def plain(words: Any) -> str:
    """One line of a table: nothing in it may break the table or turn into a link."""
    return " ".join(str(words or "").split()).translate({ord(c): None for c in "|`<>[]*_"})[:200]


def back(fix: dict) -> str:
    did = DID.get(fix.get("result") or "", "wasn't tried to the end")
    hurt = {"shut": " It is closed for a moment on the way.", "errors": " Some calls fail on the way."}.get((fix.get("hurt") or {}).get("signal", ""), "")
    when = (f" after {fix['backAfter']:g} min" if fix.get("backAfter") else " at once") if fix.get("result") == "helped" else ""
    return did + when + "." + hurt


def named(fix: dict) -> str:
    """Its name, for those that may be asked for: it healed the copy, and it can be done in the shop too."""
    return f"`{fix['id']}`" if fix.get("result") == "helped" and fix.get("remedy") and not fix["remedy"].get("only") else ""


def page(told: dict) -> str:
    plan, out = told.get("plan"), []
    if plan:
        cause = plan["cause"]
        ask = next(f for f in plan["fixes"] if f["id"] == plan["recommended"])
        out += [f"## May I? {plain(ask['words'])}", "",
                f"The cause: **{plain(cause['words'])}**. A healthy copy with only that fails like the shop: {cause['held']} of {cause['of']} signs the same. Taken away again, the copy healed.",
                "", "What this doesn't show: two troubles at once, or a cause nobody suspected. " + ("" if cause.get("beside") else f"No other trouble in {plain(name(cause['part']))} was tried. ")
                + ("" if (told.get("control") or {}).get("calm") else "No untouched copy was watched beside it.")]
        if plan.get("heard") is False:
            out += ["", "The investigator hasn't answered yet. This change really happened and is proven, so we didn't wait."]
        out += ["", "**To say yes**, open *Review deployments* on this page, tick `production`, put exactly this in the comment, and approve:", "", "```", f"yes {ask['id']} {plan['fingerprint']}", "```", "",
                "Anything else, or *Reject*, changes nothing in the shop. For another fix that healed the copy, put its name in place of the second word.", "",
                "| The fix | Its name | On a copy broken the same way |", "|---|---|---|"]
        out += [f"| {plain(f['words'])} | {named(f)} | {back(f)} |" for f in plan["fixes"]]
    else:
        out += ["## No question this time", "", f"Pager stopped: {plain(told.get('why'))}. Nothing was changed in the shop."]
    if told.get("suspects"):
        out += ["", "| What was suspected | By | Was it? |", "|---|---|---|"]
        out += [f"| {plain(s.get('words'))} | {' and '.join('what changed' if b == 'changed' else 'the investigator' for b in s.get('by', []))} | {'**it was this**' if s['id'] == told.get('cause') else WAS.get(s.get('verdict') or '', 'not tried to the end')} |" for s in told["suspects"]]
    return "\n".join(out) + "\n"
