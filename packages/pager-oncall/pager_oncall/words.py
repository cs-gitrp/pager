"""The shop's parts by the names people use."""
import json
from pathlib import Path

SHOP = json.loads((Path(__file__).parent / "shop.json").read_text(encoding="utf8"))
NAMES: dict = SHOP["parts"]
PARTS = tuple(NAMES)
CALLS = [tuple(c) for c in SHOP["calls"]]
STORES = ("astronomy-db", "valkey-cart", "kafka")


def known(said) -> str | None:
    """The part somebody means, or None if the shop has no such part. "checkout-service" and "Checkout service" are checkout."""
    plain = str(said or "").strip().lower()
    for end in ("", "service", "svc", "deployment", "pod"):
        short = plain.removesuffix(end).rstrip(" -_")
        if hit := next((p for p, n in NAMES.items() if short in (p, n.lower())), None):
            return hit
    return None


def name(part: str) -> str:
    return NAMES.get(part, part)


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]
