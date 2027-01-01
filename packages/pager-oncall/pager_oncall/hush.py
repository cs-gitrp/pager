"""Keys and passwords stay on the machine that saw them. Everything a machine says goes through `hush` first (wire.py).

Two rules. A setting of a container may be said only if it has a shape no key has (`plain`): a number, an address, one short word. So an unknown
kind of key is kept back too. Any other text is searched for what keys look like (`SHAPES`): that is a net, and a net has holes.
"""
from __future__ import annotations
import re

KEPT = "(kept back)"
NAMED = re.compile(r"pass|pwd|secret|token|credential|(?:api|access|private|signing|encryption|master|ssh)[_-]?key|(?:^|[^a-z])(?:pw|dsn|cookie|sig|salt)(?:$|[^a-z])|pin$|signature|auth(?!or)", re.I)      # anywhere in the name: DBPASS, clientSecret
FLAG = re.compile(r"--?[a-z][a-z0-9-]*", re.I)
AMOUNT = r"-?[\d.]{1,20}[a-zA-Z%]{0,3}|true|false|(?:[a-z]{2,10}://)?[a-z0-9.-]{1,80}:\d{1,5}(?:/[a-z/]{0,40})?"
PLAIN, AMOUNTS = re.compile(AMOUNT + r"|[a-z]{1,20}", re.I), re.compile(AMOUNT + r"|(?:/[a-z0-9._-]{1,30}){1,8}", re.I)
SHAPES = [re.compile(s) for s in (
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)",
    r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]*",                                                        # a signed pass (JWT)
    r"\b(?:gh[pousr]_|github_pat_|glpat-|sk-|sk_live_|rk_live_|xox[abprs]-|hf_|AKIA|ASIA|AIza|ya29\.)[\w.-]{12,}",
    r"(?<=://)[^\s/:@]*:[^\s/@]+(?=@)",                                                          # name:password@ in an address
    r"(?i)(?<=bearer )[\w.~+/=-]{12,}",
    r"(?i)(?<=basic )[\w+/=-]{12,}",
    r"""(?i)(?<![a-z])(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)["']?\s*[=:]\s*["']?[^\s"',;&]{4,}""")]


def plain(name: str, value: str) -> bool:
    """May this setting be said aloud?"""
    return not NAMED.search(name) and not re.search(r"key", name, re.I) and bool(PLAIN.fullmatch(value))


def harmless(words: list[str] | None) -> bool:
    """May this command be said aloud? A key can stand anywhere in one: glued to a letter (-pSECRET), or as the next word. So what belongs to an option has to be a number, an address or a path,
    nothing may belong to a one-letter option, and only words that stand alone may be words."""
    before = ""
    for word in words or []:
        option, _, value = word.partition("=")
        if FLAG.fullmatch(option):
            if NAMED.search(option) or (value and not AMOUNTS.fullmatch(value)) or (option[1] != "-" and len(word) > 2):
                return False
            before = "" if value else option
        elif (len(before) == 2) or not (AMOUNTS if before else re.compile(PLAIN.pattern + "|" + AMOUNTS.pattern, re.I)).fullmatch(word):
            return False
        else:
            before = ""
    return True


def text(said: str) -> str:
    for shape in SHAPES:
        said = shape.sub(KEPT, said)
    return said


def hush(what):
    """The same thing without what looks like a key, however deep it is."""
    if isinstance(what, str):
        return text(what)
    if isinstance(what, list):
        return [hush(x) for x in what]
    if isinstance(what, dict):
        return {text(k): KEPT if isinstance(v, str) and v and NAMED.search(k) else hush(v) for k, v in what.items()}
    return what


def kept(fields: dict) -> list[str]:
    """The names of what may not be said of a changed container: settings and commands that don't look harmless, and an image with a key in its address."""
    out = [e["name"] for e in fields.get("env", []) if e.get("value") and not plain(e["name"], e["value"])]
    return out + [what for what in ("command", "args") if not harmless(fields.get(what))] + (["image"] if hush(fields.get("image")) != fields.get("image") else [])
