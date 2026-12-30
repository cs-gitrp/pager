"""Could the pass bars of the 24 December plan ever be met, and what does a fair test need?

Run: python docs/proof/bars.py   (numpy only, about half a minute). Writes results/plan-check/bars.json.
Everything here is simulated. No Pager result exists yet.
"""
import json, pathlib, platform
import numpy as np

SEED = 20261230
rng = np.random.default_rng(SEED)
SPREAD = 0.15  # how much the true gain differs from one kind of fault to the next (a guess, stated)


def paired(runs, kinds, each, gain):
    """Mean difference per kind of fault, for `runs` imaginary experiments."""
    eff = rng.normal(gain, SPREAD, (runs, kinds))
    base = rng.uniform(0.2, 0.6, (runs, kinds))
    a = rng.random((runs, kinds, each)) < np.clip(base + eff / 2, 0, 1)[..., None]
    b = rng.random((runs, kinds, each)) < np.clip(base - eff / 2, 0, 1)[..., None]
    return a.astype(float) - b


def sign_flip(d, flips=2000):
    """Share of experiments a one-sided 2.5% sign-flip test on the per-kind means calls a win."""
    m = d.mean(2)
    k = m.shape[1]
    s = np.array(np.meshgrid(*[[-1, 1]] * k)).reshape(k, -1).T if k <= 11 else rng.choice([-1, 1], (flips, k))
    p = (m @ s.T / k >= m.mean(1)[:, None] - 1e-12).mean(1)
    return float((p <= 0.025).mean())


def bootstrap(d, draws=400):
    """The old rule: the lower end of a 95% cluster bootstrap is above zero."""
    win = 0
    for x in d:
        k, e = x.shape
        c, i = rng.integers(0, k, (draws, k)), rng.integers(0, e, (draws, k, e))
        win += np.quantile(x[c[:, :, None], i].mean((1, 2)), 0.025) > 0
    return win / len(d)


def ece(p, y, bins):
    b = np.minimum((p * bins).astype(int), bins - 1)
    return sum(abs(p[b == i].mean() - y[b == i].mean()) * (b == i).mean() for i in range(bins) if (b == i).any())


out = {"seed": SEED, "simulated": True, "spread_between_kinds": SPREAD, "python": platform.python_version(), "numpy": np.__version__}

out["old_headline_test"] = {
    "design": "4 kinds of fault in the held-out families, 10 episodes each",
    "smallest_possible_one_sided_p": 1 / 2**4,
    "chance_to_show_a_real_gain": {f"+{int(g*100)}": {"cluster_bootstrap": bootstrap(paired(300, 4, 10, g)),
                                                      "sign_flip": sign_flip(paired(1500, 4, 10, g))} for g in (0.0, 0.1, 0.2, 0.3)},
}
out["new_headline_test"] = {
    f"{k} kinds x {e}": {f"+{int(g*100)}": sign_flip(paired(1500, k, e, g)) for g in (0.0, 0.1, 0.15, 0.2, 0.25)}
    for k, e in ((12, 8), (20, 6), (24, 5), (30, 5), (30, 8))
}
cal = {}
for n in (80, 150, 240, 480):
    for bins in (15, 5):
        v = []
        for _ in range(3000):
            p = rng.beta(2.2, 1.6, n)
            v.append(ece(p, rng.random(n) < p, bins))
        cal[f"n={n}, {bins} bins"] = {"mean_ece": round(float(np.mean(v)), 3), "passes_0.08": round(float(np.mean(np.array(v) <= 0.08)), 3),
                                      "95th_percentile": round(float(np.quantile(v, 0.95)), 3)}
out["perfectly_calibrated_agent"] = cal
out["zero_bad_events_in_n"] = {str(n): round(1 - 0.05 ** (1 / n), 4) for n in (50, 100, 300, 700)}

path = pathlib.Path(__file__).parents[2] / "results" / "plan-check" / "bars.json"
path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1))
