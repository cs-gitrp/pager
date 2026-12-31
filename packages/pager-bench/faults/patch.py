"""Change one place in somebody else's file, or stop."""
import sys


def once(text, old, new):
    if text.count(old) != 1:
        sys.exit(f"the shop's file changed: {old!r} found {text.count(old)} times")
    return text.replace(old, new)
