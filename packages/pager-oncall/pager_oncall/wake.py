"""Waits until the real shop has said something:   python -m pager_oncall.wake alert|recorded   Ends with 0 once it has, with 3 if the day is over without it."""
import sys
import time

from .wire import here

OVER = ("nobody woken", "the machine failed")
ORDER = ["opening", "warming", "selling", "alert", "recorded"]


def main(wanted: str, limit=75 * 60) -> int:
    wire, end = here(None), time.time() + limit
    while time.time() < end:
        phase = wire.hear("production").get("production", {}).get("state", {}).get("phase")
        if phase in OVER:
            return 3
        if phase and (phase not in ORDER or ORDER.index(phase) >= ORDER.index(wanted)):
            return 0
        time.sleep(10)
    return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
