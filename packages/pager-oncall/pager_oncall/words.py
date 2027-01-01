"""The shop's parts by the names people use."""
import json
from pathlib import Path

SHOP = json.loads((Path(__file__).parent / "shop.json").read_text(encoding="utf8"))
NAMES: dict = SHOP["parts"]
PARTS = tuple(NAMES)
CALLS = [tuple(c) for c in SHOP["calls"]]
STORES = ("astronomy-db", "valkey-cart", "kafka")


def name(part: str) -> str:
    return NAMES.get(part, part)


def cap(text: str) -> str:
    return text[:1].upper() + text[1:]
