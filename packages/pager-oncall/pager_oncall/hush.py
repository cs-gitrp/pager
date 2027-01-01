"""Keys and passwords stay on the machine that saw them. Everything a machine says goes through `hush` first (wire.py).

Two rules. A setting of a container may be said only if it has a shape no key has (`plain`): a number, an address, one short word. So an unknown
kind of key is kept back too. Any other text is searched for what keys look like (`SHAPES`): that is a net, and a net has holes.
"""
from __future__ import annotations
import re

KEPT = "(kept back)"
NAMED = re.compile(r"(?:^|[^a-z])(?:pass|passwd|password|passphrase|pwd|secrets?|tokens?|credentials?|api_?key|(?:access|private|secret|signing|encryption)_?key|dsn|auth|cookie|salt)(?:$|[^a-z])", re.I)
PLAIN = re.compile(r"-?[\d.]{1,20}[a-zA-Z%]{0,3}|true|false|(?:[a-z]{2,10}://)?[a-z0-9.-]{1,80}:\d{1,5}(?:/[a-z/]{0,40})?|[a-z]{1,20}", re.I)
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
    return not NAMED.search(name) and bool(PLAIN.fullmatch(value))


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
    """The names of what may not be said of a changed container: settings that don't look harmless, and a command with something like a key in it."""
    out = [e["name"] for e in fields.get("env", []) if e.get("value") and not plain(e["name"], e["value"])]
    return out + [what for what in ("image", "command", "args") if hush(fields.get(what)) != fields.get(what)]
