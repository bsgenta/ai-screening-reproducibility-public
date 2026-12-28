"""Choose the number of runs per period by simulation from a pilot's frequency profile.

The pilot gives an estimate p_i of how often each paper is included. We then
ask: if the tool did not change, what does REP look like with n runs per
period, and if it changed in a stated way, how often would the permutation
test notice?

Caveat to state in any report: a short pilot cannot see papers that are
included very rarely, so the profile understates the long tail and these
numbers are somewhat optimistic.
"""
from __future__ import annotations

import numpy as np

from .measures import permutation_test, rep


def population_rep(pA, pB):
    den = np.maximum(pA, pB).sum()
    return 1.0 if den == 0 else float(np.minimum(pA, pB).sum() / den)


def drift_scenarios(p, delta=0.3, factor=0.8):
    """Two stylised ways the tool could change, built from the pilot profile.

    composition: the ten least certain papers move by +/- delta, alternately,
                 so the expected number of inclusions barely changes
    stringency:  every inclusion probability is multiplied by `factor`
    """
    p = np.asarray(p, float)
    order = np.argsort(np.abs(p - 0.5))[: min(10, len(p))]
    comp = p.copy()
    for j, i in enumerate(order):
        comp[i] = np.clip(comp[i] + (delta if j % 2 == 0 else -delta), 0, 1)
    return {"no drift": p.copy(), "composition": comp, "stringency": np.clip(p * factor, 0, 1)}


def simulate(p, pB, n, sims, rng):
    """Mean plug-in REP over simulated studies with n runs per period."""
    a = rng.binomial(n, p, size=(sims, len(p))) / n
    b = rng.binomial(n, pB, size=(sims, len(pB))) / n
    den = np.maximum(a, b).sum(1)
    num = np.minimum(a, b).sum(1)
    return np.where(den == 0, 1.0, num / np.where(den == 0, 1, den))


def power_table(p, ns=(5, 10, 20, 30), sims=200, n_perm=199, alpha=0.05, seed=0):
    """For each n and scenario: true REP, mean observed REP, and how often p < alpha."""
    rng = np.random.default_rng(seed)
    p = np.asarray(p, float)
    rows = []
    for name, pB in drift_scenarios(p).items():
        truth = population_rep(p, pB)
        for n in ns:
            observed = simulate(p, pB, n, 2000, rng).mean()
            rejections = 0
            for _ in range(sims):
                XA = (rng.random((n, len(p))) < p).astype(float)
                XB = (rng.random((n, len(p))) < pB).astype(float)
                res = permutation_test(XA, XB, n_perm=n_perm, seed=int(rng.integers(1 << 30)))
                rejections += res["p_value"] <= alpha
            rows.append({"scenario": name, "n_per_period": n, "true_REP": round(truth, 3),
                         "mean_observed_REP": round(float(observed), 3),
                         "share_flagged": round(rejections / sims, 3)})
    return rows


__all__ = ["population_rep", "drift_scenarios", "simulate", "power_table", "rep"]
