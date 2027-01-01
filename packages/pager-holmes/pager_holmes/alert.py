"""The alert that wakes Pager, made from the recording the way a plain alert rule would:   python -m pager_holmes.alert WHERE.json > alert.txt

It watches only what a customer meets: the front of the shop and the checkout. It fires when, two minutes in a row, 3 more requests in 100 fail than normal,
or the slowest of 20 takes 2.5 times as long. Normal is the middle value of the first eight minutes it sees. It says what it saw and nothing about why. A running shop is watched with the same rule: then `since` is where its calm began.
"""
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

WATCHED = ("frontend", "checkout")
SERVED = 'span_kind=~"SPAN_KIND_SERVER|SPAN_KIND_CONSUMER"'
MINUTES, NORMAL, IN_A_ROW = 22, 8, 2


def series(where: dict, query: str) -> dict:
    q = urllib.parse.urlencode({"query": query, "start": where.get("since", where["now"] - 60 * MINUTES), "end": where["now"], "step": 60})
    with urllib.request.urlopen(f"{where['prometheus']}/api/v1/query_range?{q}", timeout=60) as r:
        found = json.load(r)["data"]["result"]
    return {int(t): float(v) for s in found for t, v in s["values"] if v not in ("NaN", "+Inf")}


def since(values: dict, too_much) -> tuple[float, int] | None:
    """(what is normal, the first of the minutes in a row that are too much), or nothing."""
    ticks = sorted(values)
    if len(ticks) <= NORMAL + IN_A_ROW:
        return None
    normal = median(values[t] for t in ticks[:NORMAL])
    for i in range(NORMAL, len(ticks) - IN_A_ROW + 1):
        if all(too_much(values[t], normal) for t in ticks[i:i + IN_A_ROW]):
            return normal, ticks[i]
    return None


def alert(where: dict) -> str | None:
    clock = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M UTC")          # noqa: E731
    lines = []
    for part in WATCHED:
        calls = f'traces_span_metrics_calls_total{{service_name="{part}",{SERVED}}}'
        bad = f'traces_span_metrics_calls_total{{service_name="{part}",{SERVED},status_code="STATUS_CODE_ERROR"}}'
        failing = series(where, f"(sum(increase({bad}[1m])) or vector(0)) / sum(increase({calls}[1m]))")
        slow = series(where, f'histogram_quantile(0.95, sum by (le) (increase(traces_span_metrics_duration_milliseconds_bucket{{service_name="{part}",{SERVED}}}[1m])))')
        if hit := since(failing, lambda v, n: v > n + 0.03):
            worst = max(v for t, v in failing.items() if t >= hit[1])
            lines.append(f"- {part}: up to {100 * worst:.0f}% of requests fail since {clock(hit[1])} (normally {100 * hit[0]:.1f}%)")
        if hit := since(slow, lambda v, n: v > 2.5 * n):
            worst = max(v for t, v in slow.items() if t >= hit[1])
            lines.append(f"- {part}: 95th percentile latency up to {worst:.0f} ms since {clock(hit[1])} (normally {hit[0]:.0f} ms)")
    if not lines:
        return None
    return (f"Alert, {clock(where['now'])}. An online shop running in Kubernetes, namespace default:\n" + "\n".join(lines)
            + "\n\nWhat is the root cause? Metrics are in Prometheus, logs in Loki, traces in Tempo.")


if __name__ == "__main__":
    text = alert(json.loads(Path(sys.argv[1]).read_text()))
    if not text:
        sys.exit("nothing to wake anybody for")
    print(text)
