import itertools
import math

import numpy as np
import pytest

from screenrepro import measures as m


def batch(counts, n):
    """0/1 matrix with n runs in which paper i is included in counts[i] runs."""
    X = np.zeros((n, len(counts)))
    for i, c in enumerate(counts):
        X[:c, i] = 1
    return X


def test_worked_example_from_the_memo():
    XA, XB = batch([5, 5, 4, 2, 0], 5), batch([5, 4, 2, 0, 1], 5)
    parts = m.rep_parts(XA, XB)
    assert parts["REP"] == pytest.approx(11 / 17)
    assert parts["dropped"] == pytest.approx(5 / 17)
    assert parts["gained"] == pytest.approx(1 / 17)
    assert parts["swap"] == pytest.approx(2 / 17)
    assert parts["volume"] == pytest.approx(4 / 17)
    assert parts["dropped"] + parts["gained"] == pytest.approx(1 - parts["REP"])
    assert parts["swap"] + parts["volume"] == pytest.approx(1 - parts["REP"])


def test_single_runs_give_plain_jaccard():
    XA, XB, _ = m.align([{"a", "b", "c"}], [{"b", "c", "d", "e"}])
    assert m.rep(XA, XB) == pytest.approx(2 / 5)


def test_desiderata_on_random_batches():
    rng = np.random.default_rng(0)
    for _ in range(200):
        nA, nB, P = rng.integers(1, 7), rng.integers(1, 7), rng.integers(1, 12)
        XA = (rng.random((nA, P)) < rng.random(P)).astype(float)
        XB = (rng.random((nB, P)) < rng.random(P)).astype(float)
        r = m.rep(XA, XB)
        assert 0 <= r <= 1
        assert m.rep(XB, XA) == pytest.approx(r)                                   # D2 symmetry
        assert m.rep(XA[rng.permutation(nA)], XB[rng.permutation(nB)]) == pytest.approx(r)  # D1 order
        pad = lambda X: np.hstack([X, np.zeros((X.shape[0], 50))])                  # noqa: E731
        assert m.rep(pad(XA), pad(XB)) == pytest.approx(r)                         # D3 never-selected
        same = np.allclose(XA.mean(0), XB.mean(0))
        assert (r == pytest.approx(1.0)) == same                                   # D5


def test_marginal_sufficiency():
    # D4: the same frequencies arranged differently across runs give the same REP
    XA1 = np.array([[1, 1, 0], [1, 0, 0], [0, 0, 1.0]])
    XA2 = np.array([[1, 0, 1], [1, 1, 0], [0, 0, 0.0]])
    XB = np.array([[1, 1, 1], [0, 1, 0.0]])
    assert m.rep(XA1, XB) == pytest.approx(m.rep(XA2, XB))


def test_monotone_when_a_frequency_moves_closer():
    # D6: paper 0 moves from 1/4 toward B's 4/4
    XB = batch([4, 2], 4)
    values = [m.rep(batch([c, 2], 4), XB) for c in range(0, 5)]
    assert values == sorted(values)
    assert values[-1] == pytest.approx(1.0)


def test_empty_and_disjoint():
    assert m.rep(np.zeros((3, 4)), np.zeros((2, 4))) == 1.0
    XA, XB, _ = m.align([{"a"}, {"a"}], [{"b"}, {"b"}])
    assert m.rep(XA, XB) == 0.0
    with pytest.raises(ValueError):
        m.rep(np.zeros((0, 3)), np.zeros((2, 3)))


def test_unequal_batch_sizes_use_frequencies():
    XA, XB = batch([2, 1], 2), batch([4, 2], 4)        # frequencies (1, .5) in both
    assert m.rep(XA, XB) == pytest.approx(1.0)


def test_align_handles_empty_runs_and_empty_batches():
    XA, XB, keys = m.align([set(), {"x"}], [{"y"}])
    assert keys == ["x", "y"] and XA.shape == (2, 2) and XB.shape == (1, 2)
    assert XA.sum() == 1 and XB.sum() == 1
    X, X0, keys = m.align([{"a"}], [])
    assert X.shape == (1, 1) and X0.shape == (0, 1)


def test_within_batch_measures():
    X = batch([3, 3], 3)
    assert m.within_batch_jaccard(X) == 1.0 and m.pairwise_overlap(X) == 1.0
    assert math.isnan(m.within_batch_jaccard(X[:1]))
    # two runs {a,b} and {b,c}: Jaccard 1/3; overlap = sum c(c-1) / ((M-1) sum c) = 2 / 4
    Y, _, _ = m.align([{"a", "b"}, {"b", "c"}], [])
    assert m.within_batch_jaccard(Y) == pytest.approx(1 / 3)
    assert m.pairwise_overlap(Y) == pytest.approx(0.5)
    assert m.frequency_profile(Y) == {1: 2, 2: 1}
    assert m.cross_batch_jaccard(Y[:1], Y[1:]) == pytest.approx(1 / 3)


def test_permutation_test_is_exact_for_small_batches():
    XA, XB = batch([3, 3, 0, 0], 3), batch([0, 0, 3, 3], 3)     # completely different periods
    res = m.permutation_test(XA, XB)
    assert res["method"] == "exact" and res["n_splits"] == math.comb(6, 3)
    assert res["REP"] == 0.0
    # only the observed labelling and its mirror image are this extreme
    assert res["p_value"] == pytest.approx(2 / 20)


def test_permutation_test_within_groups_exchanges_like_with_like():
    rng = np.random.default_rng(7)
    XA, XB = (rng.random((4, 12)) < 0.5).astype(float), (rng.random((5, 12)) < 0.5).astype(float)
    ga, gb = ["m1", "m1", "m0", "m0"], ["m1", "m0", "m0", "m0", "m1"]
    res = m.permutation_test(XA, XB, groups_a=ga, groups_b=gb)
    # four runs keep the mark, two of them in A; five drop it, two of them in A
    assert res["method"] == "exact" and res["within_groups"] is True
    assert res["n_splits"] == math.comb(4, 2) * math.comb(5, 2)
    # the same answer by brute force: every relabelling of the nine runs that keeps the group counts
    pool, labels, observed = np.vstack([XA, XB]), ga + gb, m.rep(XA, XB)
    null = []
    for chosen in itertools.combinations(range(9), 4):
        if sorted(labels[i] for i in chosen) == sorted(ga):
            rest = [i for i in range(9) if i not in chosen]
            null.append(m.rep(pool[list(chosen)], pool[rest]))
    assert len(null) == res["n_splits"]
    assert res["p_value"] == pytest.approx(np.mean(np.array(null) <= observed + 1e-12))
    assert res["null_mean"] == pytest.approx(np.mean(null))

    # one group only: the same test as without groups
    plain = m.permutation_test(XA, XB)
    same = m.permutation_test(XA, XB, groups_a=["g"] * 4, groups_b=["g"] * 5)
    assert plain["within_groups"] is False and same["n_splits"] == plain["n_splits"] == math.comb(9, 4)
    assert same["p_value"] == pytest.approx(plain["p_value"])

    # periods made of different kinds of run cannot be told apart from a difference between the kinds
    apart = m.permutation_test(batch([3, 3, 0, 0], 3), batch([0, 0, 3, 3], 3), groups_a=["m1"] * 3, groups_b=["m0"] * 3)
    assert apart["REP"] == 0.0 and apart["n_splits"] == 1 and apart["p_value"] == 1.0

    # too many relabellings to list: random ones, still within the groups, and repeatable
    big_a, big_b = (rng.random((8, 30)) < 0.5).astype(float), (rng.random((8, 30)) < 0.5).astype(float)
    groups = ["m1"] * 4 + ["m0"] * 4
    one = m.permutation_test(big_a, big_b, n_perm=300, seed=5, groups_a=groups, groups_b=groups)
    two = m.permutation_test(big_a, big_b, n_perm=300, seed=5, groups_a=groups, groups_b=groups)
    assert one["method"] == "monte_carlo" and one["n_splits"] == 300 and one == two
    with pytest.raises(ValueError, match="one entry for each run"):
        m.permutation_test(XA, XB, groups_a=["m1"], groups_b=gb)


def test_a_difference_between_kinds_of_run_is_not_taken_for_a_change():
    """If dropping the question mark makes Elicit include more, and one period has more such runs,
    the plain test flags a change too often. The test within groups does not."""
    rng = np.random.default_rng(11)
    p = np.r_[np.full(30, 0.97), rng.uniform(0.15, 0.85, 60)]
    more = np.clip(p * 1.6, 0, 1)                                   # runs that drop the mark include more
    draw = lambda q, n: (rng.random((n, len(q))) < q).astype(float)  # noqa: E731
    plain = grouped = 0
    for s in range(150):
        XA = np.vstack([draw(p, 8), draw(more, 2)])                 # period A: eight keep, two drop
        XB = np.vstack([draw(p, 2), draw(more, 8)])                 # period B: two keep, eight drop
        ga, gb = ["m1"] * 8 + ["m0"] * 2, ["m1"] * 2 + ["m0"] * 8
        plain += m.permutation_test(XA, XB, n_perm=199, seed=s)["p_value"] <= 0.05
        grouped += m.permutation_test(XA, XB, n_perm=199, seed=s, groups_a=ga, groups_b=gb)["p_value"] <= 0.05
    assert plain >= 60            # nothing changed between the periods, yet it is flagged again and again
    assert grouped <= 17          # nominal 7.5 of 150


def test_permutation_test_identical_batches_are_not_flagged():
    X = batch([4, 4, 2], 4)
    res = m.permutation_test(X, X.copy())
    assert res["REP"] == 1.0 and res["p_value"] == 1.0


def test_permutation_test_monte_carlo_and_calibration():
    rng = np.random.default_rng(3)
    p = np.r_[np.full(15, 0.95), rng.uniform(0.2, 0.8, 10), np.full(100, 0.02)]
    draw = lambda q, n: (rng.random((n, len(q))) < q).astype(float)   # noqa: E731
    res = m.permutation_test(draw(p, 12), draw(p * 0.6, 12), n_perm=499, seed=1)
    assert res["method"] == "monte_carlo" and res["p_value"] <= 0.01
    # no drift: p-values should not pile up near zero
    flagged = sum(m.permutation_test(draw(p, 8), draw(p, 8), n_perm=199, seed=s)["p_value"] <= 0.05
                  for s in range(120))
    assert flagged <= 14          # nominal 6 of 120; 14 is far in the tail
