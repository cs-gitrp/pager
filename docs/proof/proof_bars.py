"""How good must the copy test be before it helps, and can the new exam show it?

An investigator names up to three suspects. Alone, it states the first one. With Pager, each suspect is tried on a copy:
the first that passes is stated as the cause, and if none passes the answer is "can't tell".

Run: python docs/proof/proof_bars.py   (numpy only, under a minute). Writes results/plan-check/proof_bars.json.
Everything here is simulated. No Pager result exists yet.
"""
import json, pathlib, platform
import numpy as np

SEED = 20261230
rng = np.random.default_rng(SEED)
KINDS, EACH = 30, 5
SECOND, THIRD = 0.35, 0.25  # chance the true cause is the next suspect, when the ones before were wrong (a guess, stated)


def beta(mean, conc, size):
    return rng.beta(mean * conc, (1 - mean) * conc, size)


def exam(runs, first, passes_wrong, fails_right):
    """Per kind of fault: change in the share of wrong and of right stated causes when the copy test is added."""
    shape = (runs, KINDS, EACH)
    a = beta(first, 6, (runs, KINDS, 1))                    # how good the investigator is on this kind
    f = beta(passes_wrong, 8, (runs, KINDS, 1)) if passes_wrong else 0.0
    r = beta(fails_right, 8, (runs, KINDS, 1)) if fails_right else 0.0
    u = rng.random(shape)
    where = np.where(u < a, 0, np.where(rng.random(shape) < SECOND, 1, np.where(rng.random(shape) < THIRD, 2, 9)))
    done, right, wrong = (np.zeros(shape, bool) for _ in range(3))
    for i in range(3):
        true = where == i
        ok = np.where(true, rng.random(shape) >= r, rng.random(shape) < f) & ~done
        right |= ok & true
        wrong |= ok & ~true
        done |= ok
    alone = where == 0
    return wrong.mean(2) - (~alone).mean(2), right.mean(2) - alone.mean(2), wrong.mean(), right.mean()


def p_value(m, flips=4000):
    s = rng.choice([-1, 1], (flips, m.shape[1]))
    return (m @ s.T / m.shape[1] >= m.mean(1)[:, None] - 1e-12).mean(1)


out = {"seed": SEED, "simulated": True, "kinds": KINDS, "incidents_each": EACH, "python": platform.python_version(), "numpy": np.__version__,
       "true_cause_is_2nd_or_3rd_when_missed": [SECOND, THIRD]}
rows = []
for first in (0.45, 0.60, 0.75):
    for f, r in ((0.0, 0.0), (0.05, 0.15), (0.10, 0.20), (0.20, 0.30), (0.35, 0.35), (1.0, 0.0)):
        dw, dr, w, g = exam(1000, first, min(f, 0.999), r)
        rows.append({"investigator_right_alone": first, "copy_test_passes_a_wrong_cause": f, "copy_test_fails_the_right_one": r,
                     "wrong_causes_stated": [round(1 - first, 2), round(float(w), 3)], "right_causes_stated": [first, round(float(g), 3)],
                     "chance_to_show_fewer_wrong": round(float((p_value(-dw) <= 0.025).mean()), 3),
                     "chance_to_show_right_not_5_points_worse": round(float((p_value(dr + 0.05) <= 0.025).mean()), 3),
                     "chance_to_show_right_not_10_points_worse": round(float((p_value(dr + 0.10) <= 0.025).mean()), 3)})
out["with_and_without_the_copy_test"] = rows


def against_silence(runs, first, passes_wrong, fails_right, knows):
    """Pager against the same investigator that stays silent equally often, on the answers it is least sure of.
    `knows` = how well its own confidence separates right from wrong (0.5 = not at all, 1 = perfectly)."""
    shape = (runs, KINDS, EACH)
    a, f, r = (beta(m, c, (runs, KINDS, 1)) for m, c in ((first, 6), (passes_wrong, 8), (fails_right, 8)))
    u = rng.random(shape)
    where = np.where(u < a, 0, np.where(rng.random(shape) < SECOND, 1, np.where(rng.random(shape) < THIRD, 2, 9)))
    done, wrong = np.zeros(shape, bool), np.zeros(shape, bool)
    for i in range(3):
        true = where == i
        ok = np.where(true, rng.random(shape) >= r, rng.random(shape) < f) & ~done
        wrong |= ok & ~true
        done |= ok
    gap = {0.6: 0.358, 0.7: 0.742, 0.8: 1.19}[knows]  # distance between two bell curves that gives this separation
    sure = rng.normal(0, 1, shape) + gap * (where == 0)
    silent = (~done).reshape(runs, -1).sum(1)
    rank = sure.reshape(runs, -1).argsort(1).argsort(1).reshape(shape)
    wrong_own = (where != 0) & (rank >= silent[:, None, None])
    d = wrong_own.mean(2) - wrong.mean(2)
    return {"silent": round(float((~done).mean()), 3), "wrong_with_pager": round(float(wrong.mean()), 3),
            "wrong_when_only_sure_answers": round(float(wrong_own.mean()), 3), "chance_to_show_pager_better": round(float((p_value(d) <= 0.025).mean()), 3)}


out["against_an_investigator_that_stays_silent_as_often"] = {
    f"right alone {a:.0%}, test wrong {f:.0%}/{r:.0%}, own confidence {k}": against_silence(1000, a, f, r, k)
    for a in (0.45, 0.60, 0.75) for f, r in ((0.05, 0.15), (0.10, 0.20)) for k in (0.6, 0.7, 0.8)}


def bound_passes(rate, bar, kinds, each, runs=4000):
    """Share of exams where the upper end (one-sided 97.5%, over kinds) of a bad-pass rate is under the bar."""
    p = beta(rate, 8, (runs, kinds))
    m = rng.binomial(each, p) / each
    t = {30: 2.045}[kinds]
    return round(float((m.mean(1) + t * m.std(1, ddof=1) / kinds**0.5 <= bar).mean()), 3)


out["chance_to_pass_a_bar_on_wrong_causes_passed"] = {
    f"true rate {r:.0%}, bar {b:.0%}, 30 kinds x 15 wrong suspects": bound_passes(r, b, 30, 15) for b in (0.10, 0.12, 0.15) for r in (0.03, 0.05, 0.08, b)}
out["chance_to_pass_a_bar_on_the_right_cause_failed"] = {
    f"true rate {r:.0%}, bar {b:.0%}, 30 kinds x 5": bound_passes(r, b, 30, 5) for b in (0.25, 0.30) for r in (0.10, 0.15, 0.20, b)}

path = pathlib.Path(__file__).parents[2] / "results" / "plan-check" / "proof_bars.json"
path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
for x in rows: print(list(x.values()))
print(json.dumps({k: v for k, v in out.items() if k.startswith(("chance", "against"))}, indent=1))
