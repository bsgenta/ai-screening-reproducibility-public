"""Reproducibility measures for batches of screening runs.

Vocabulary
----------
run     one execution of the tool; its output is a set of included papers
batch   the runs collected in one period; stored as a 0/1 matrix with one
        row per run and one column per paper
REP     weighted Jaccard (Ruzicka) similarity of two batches' inclusion
        frequencies: sum of minima over sum of maxima

Papers that no run ever includes add nothing to any quantity here, so the
candidate pool never has to be enumerated (Desideratum 3).
"""
from __future__ import annotations

import itertools
import math

import numpy as np


# --------------------------------------------------------------------------
# building batches from sets
# --------------------------------------------------------------------------
def align(runs_a, runs_b):
    """Turn two lists of sets of paper keys into aligned 0/1 matrices.

    Returns (XA, XB, keys). Columns are the sorted union of every key that
    appears in any run of either batch.
    """
    keys = sorted(set().union(*runs_a, *runs_b)) if (runs_a or runs_b) else []
    col = {k: j for j, k in enumerate(keys)}

    def to_matrix(runs):
        X = np.zeros((len(runs), len(keys)))
        for r, included in enumerate(runs):
            for k in included:
                X[r, col[k]] = 1.0
        return X

    return to_matrix(runs_a), to_matrix(runs_b), keys


def frequencies(X):
    """Inclusion frequency of each paper: share of runs that include it."""
    X = np.asarray(X, dtype=float)
    if X.shape[0] == 0:
        raise ValueError("a batch needs at least one run")
    return X.mean(axis=0)


# --------------------------------------------------------------------------
# between-period measure
# --------------------------------------------------------------------------
def rep(XA, XB):
    """Weighted Jaccard similarity of two batches (1.0 if nothing is ever included)."""
    a, b = frequencies(XA), frequencies(XB)
    den = np.maximum(a, b).sum()
    return 1.0 if den == 0 else float(np.minimum(a, b).sum() / den)


def rep_parts(XA, XB):
    """REP plus two exact splits of 1 - REP.

    dropped + gained = 1 - REP   (what period B lost and what it added)
    swap + volume    = 1 - REP   (different papers vs more or fewer papers)
    """
    a, b = frequencies(XA), frequencies(XB)
    den = np.maximum(a, b).sum()
    if den == 0:
        return {"REP": 1.0, "dropped": 0.0, "gained": 0.0, "swap": 0.0, "volume": 0.0,
                "yield_A": 0.0, "yield_B": 0.0}
    lost = np.clip(a - b, 0, None).sum()
    gained = np.clip(b - a, 0, None).sum()
    return {
        "REP": float(np.minimum(a, b).sum() / den),
        "dropped": float(lost / den),
        "gained": float(gained / den),
        "swap": float(2 * min(lost, gained) / den),
        "volume": float(abs(lost - gained) / den),
        "yield_A": float(a.sum()),   # mean number of papers included per run
        "yield_B": float(b.sum()),
    }


# --------------------------------------------------------------------------
# within-period companions (run-to-run repeatability)
# --------------------------------------------------------------------------
def jaccard(x, y):
    """Jaccard index of two 0/1 vectors (1.0 if both are empty)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    den = np.maximum(x, y).sum()
    return 1.0 if den == 0 else float(np.minimum(x, y).sum() / den)


def within_batch_jaccard(X):
    """Mean Jaccard over all pairs of distinct runs in one batch."""
    X = np.asarray(X, float)
    pairs = list(itertools.combinations(range(X.shape[0]), 2))
    if not pairs:
        return float("nan")
    return float(np.mean([jaccard(X[r], X[s]) for r, s in pairs]))


def cross_batch_jaccard(XA, XB):
    """Mean Jaccard over every (run in A, run in B) pair.

    This is what a single-run-versus-single-run comparison estimates. It
    mixes run-to-run noise with drift, which is why REP is preferred.
    """
    XA, XB = np.asarray(XA, float), np.asarray(XB, float)
    return float(np.mean([jaccard(x, y) for x in XA for y in XB]))


def pairwise_overlap(X):
    """Average overlap of two distinct runs divided by average run size.

    Equals sum c_i (c_i - 1) / ((M - 1) sum c_i), with c_i the number of the
    M runs that include paper i. It is the large-pool limit of the
    Nogueira-Sechidis-Brown stability estimator and ignores never-included
    papers.
    """
    X = np.asarray(X, float)
    M = X.shape[0]
    c = X.sum(axis=0)
    if M < 2 or c.sum() == 0:
        return float("nan")
    return float((c * (c - 1)).sum() / ((M - 1) * c.sum()))


def frequency_profile(X):
    """How many papers were included in exactly k of the M runs, for k = 1..M."""
    X = np.asarray(X, float)
    counts = X.sum(axis=0).astype(int)
    M = X.shape[0]
    return {k: int((counts == k).sum()) for k in range(1, M + 1)}


# --------------------------------------------------------------------------
# no-drift reference: permutation test
# --------------------------------------------------------------------------
def permutation_test(XA, XB, n_perm=9999, seed=0, groups_a=None, groups_b=None):
    """Compare the observed REP with its distribution when period labels are shuffled.

    Null hypothesis: the tool's behaviour did not change, so the runs are
    exchangeable across periods. A small p-value means the two batches differ
    by more than run-to-run noise explains.

    If the number of distinct ways to split the pooled runs is at most
    n_perm, every split is enumerated and the p-value is exact.

    groups_a and groups_b give each run a group, one entry per row of XA and
    of XB. A run then changes places only with runs of its own group, so every
    relabelling leaves each period with as many runs of each group as it had.
    This is the test to use when the runs of a period are of known kinds, for
    example versions that keep the question mark and versions that drop it.
    """
    XA, XB = np.asarray(XA, float), np.asarray(XB, float)
    n_a, n_b = XA.shape[0], XB.shape[0]
    pool = np.vstack([XA, XB])
    total = n_a + n_b
    observed = rep(XA, XB)

    if groups_a is None or groups_b is None:
        n_splits = math.comb(total, n_a)
        if n_splits <= n_perm:
            null = []
            everyone = set(range(total))
            for chosen in itertools.combinations(range(total), n_a):
                rest = sorted(everyone - set(chosen))
                null.append(rep(pool[list(chosen)], pool[rest]))
            null = np.array(null)
            p_value = float((null <= observed + 1e-12).mean())   # includes the observed split
            method = "exact"
        else:
            rng = np.random.default_rng(seed)
            null = np.empty(n_perm)
            for j in range(n_perm):
                idx = rng.permutation(total)
                null[j] = rep(pool[idx[:n_a]], pool[idx[n_a:]])
            p_value = float((1 + (null <= observed + 1e-12).sum()) / (n_perm + 1))
            method = "monte_carlo"
        grouped = False
    else:
        labels = [str(g) for g in groups_a] + [str(g) for g in groups_b]
        if len(groups_a) != n_a or len(groups_b) != n_b:
            raise ValueError("groups_a and groups_b need one entry for each run")
        # for each group: the pooled rows that belong to it, and how many of them period A holds
        blocks = []
        for g in sorted(set(labels)):
            members = [i for i, lab in enumerate(labels) if lab == g]
            blocks.append((members, sum(1 for i in members if i < n_a)))
        n_splits = math.prod(math.comb(len(members), k) for members, k in blocks)
        if n_splits <= n_perm:
            null = []
            for parts in itertools.product(*[itertools.combinations(members, k) for members, k in blocks]):
                in_a = np.zeros(total, dtype=bool)
                in_a[[i for part in parts for i in part]] = True
                null.append(rep(pool[in_a], pool[~in_a]))
            null = np.array(null)
            p_value = float((null <= observed + 1e-12).mean())   # includes the observed split
            method = "exact"
        else:
            rng = np.random.default_rng(seed)
            null = np.empty(n_perm)
            for j in range(n_perm):
                in_a = np.zeros(total, dtype=bool)
                for members, k in blocks:
                    if k:
                        in_a[rng.permutation(members)[:k]] = True
                null[j] = rep(pool[in_a], pool[~in_a])
            p_value = float((1 + (null <= observed + 1e-12).sum()) / (n_perm + 1))
            method = "monte_carlo"
        grouped = True

    return {
        "REP": observed,
        "null_mean": float(null.mean()),
        "null_q05": float(np.quantile(null, 0.05)),
        "p_value": p_value,
        "method": method,
        "n_splits": int(len(null)),
        "within_groups": grouped,
    }
