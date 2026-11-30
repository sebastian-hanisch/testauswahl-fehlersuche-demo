"""Jede Einheit an Mini-Instanzen mit Handrechnung (kleines Programm A bis E, sechs Pfade t1 bis t6)."""

from fractions import Fraction

import numpy as np
import pytest

import tfs_faults as FA
import tfs_localize as L
import tfs_programs as PR
import tfs_select as S
import tfs_solver as SO
from conftest import CLASSES, hand_matrix, suite
from tfs_rng import SplitMix64


def names(groups):
    return sorted("".join(CLASSES[c] for c in g) for g in groups)


# --- Programme ---------------------------------------------------------------------------------------------------------------------------

def test_run_a_follows_each_branch_by_probability():
    program = [("block", 0), ("wenn", 1.0, [("block", 1)], [("block", 2)]), ("wenn", 0.0, [("block", 3)], [])]
    assert PR.run_a(program, SplitMix64(1), set()) == {0, 1}


def test_walk_b_ends_at_the_last_state():
    successors = [([1], [1.0]), ([2], [1.0])]
    assert PR.walk_b(successors, SplitMix64(1)) == {0, 1, 2}
    assert PR.walk_b([([0], [1.0])], SplitMix64(1), limit=3) == {0}


def test_run_c_visits_certain_blocks_and_calls():
    blocks = [[(0, 1.0)], [(1, 1.0), (2, 0.0)]]
    calls = [[(1, 1.0)], []]
    assert PR.run_c(blocks, calls, 1, SplitMix64(3)) == {0, 1}


def test_merge_classes_drops_unused_and_merges_equal_columns():
    matrix = np.array([[1, 0, 1, 0, 0], [0, 0, 0, 1, 0], [1, 0, 1, 1, 0]], dtype=bool)
    merged, members = PR.merge_classes(matrix)
    assert members == ((0, 2), (3,))
    assert merged.tolist() == [[True, False], [False, True], [True, True]]


def test_sample_returns_distinct_items():
    rng = SplitMix64(5)
    for _ in range(50):
        got = PR.sample(rng, range(10), 4)
        assert len(set(got)) == 4 and set(got) <= set(range(10))


@pytest.mark.parametrize("art", PR.ARTS)
def test_programs_are_reproducible_with_12_to_40_classes_and_300_tests(art):
    for seed in range(6):
        a, b = PR.make_program(art, seed), PR.make_program(art, seed)
        assert np.array_equal(a.matrix, b.matrix) and a.members == b.members
        assert a.matrix.shape[0] == 300 and PR.MIN_CLASSES <= a.classes <= PR.MAX_CLASSES
        columns = {a.matrix[:, c].tobytes() for c in range(a.classes)}
        assert len(columns) == a.classes and a.matrix.any(axis=0).all()
    assert not np.array_equal(PR.make_program("A", 0).matrix[:, :12], PR.make_program("B", 0).matrix[:, :12])


# --- Auswahlregeln ---------------------------------------------------------------------------------------------------------------------------

def test_requirement_rows_of_the_hand_program(hand):
    assert S.cover_rows(hand).shape == (5, 6) and S.pair_rows(hand).shape == (10, 6) and S.separating_rows(hand).shape == (15, 6)
    ab = S.pair_rows(hand)[0]                                       # Paar A, B: getrennt von t5 und t6
    assert [i for i, v in enumerate(ab) if v] == suite("t5", "t6")


def test_covers_separates_and_unseparated_pairs(hand):
    assert S.covers(hand, suite("t1", "t6")) and not S.separates(hand, suite("t1", "t6"))
    assert S.unseparated_pairs(hand, suite("t1", "t6")) == 3 and S.unseparated_pairs(hand, suite("t1", "t5")) == 2
    assert S.separates(hand, suite("t2", "t3", "t5")) and not S.covers(hand, suite("t1"))
    assert S.unseparated_pairs(hand, suite("t2", "t3", "t5")) == 0


@pytest.mark.parametrize("k,expected", [(1, 1), (2, 2), (3, 2), (4, 3), (7, 3), (8, 4), (20, 5), (40, 6)])
def test_lower_bound_is_ceil_log2(k, expected):
    assert S.lower_bound_separating(k) == expected


def test_greedy_hitting_takes_the_largest_gain():
    rows = np.array([[1, 0, 0], [1, 0, 1], [0, 1, 1], [0, 0, 1]], dtype=bool)
    assert S.greedy_hitting(rows, SplitMix64(0)) == [2, 0]
    with pytest.raises(ValueError):
        S.greedy_hitting(np.zeros((1, 2), dtype=bool), SplitMix64(0))


def test_greedy_separating_separates(hand):
    for seed in range(10):
        picked = S.greedy_separating(hand, SplitMix64(seed))
        assert S.separates(hand, picked) and len(picked) >= 3


def test_pick_best_ignores_forbidden_and_breaks_ties_by_chance():
    seen = {S.pick_best([3, 5, 5, 5], [2], SplitMix64(s)) for s in range(60)}
    assert seen == {1, 3}


def test_most_diverse_starts_with_the_largest_test(hand):
    picked = S.most_diverse(hand, 3, SplitMix64(0))
    assert picked[0] == suite("t1")[0]                              # t1 führt vier Klassen aus
    assert picked[1] == suite("t6")[0]                              # größter Abstand zu t1: t6 (B, C, D, E verschieden)
    assert len(set(picked)) == 3


def test_fill_rarest_prefers_unseen_classes(hand):
    picked = S.fill_rarest(hand, suite("t4"), 2, SplitMix64(1))     # t4 = AB: seltenste sind C, D, E (0-mal): t1 (D, E) oder t5 (C, D)
    assert picked[1] in suite("t1", "t5")


def test_additional_coverage_restarts_after_full_coverage(hand):
    picked = S.additional_coverage(hand, 4, SplitMix64(2))
    assert len(set(picked)) == 4 and S.covers(hand, picked[:2])


def test_fill_random_keeps_the_base_and_never_repeats(hand):
    for seed in range(20):
        picked = S.fill_random(hand, [1], 4, SplitMix64(seed))
        assert picked[0] == 1 and len(set(picked)) == 4


# --- Löser -------------------------------------------------------------------------------------------------------------------------------

def test_solver_finds_the_hand_optima(hand):
    cover = SO.smallest_cover(hand)
    assert cover.proven and len(cover.tests) == 2 and S.covers(hand, cover.tests)
    separating = SO.smallest_separating(hand)
    assert separating.proven and len(separating.tests) == 3 and S.separates(hand, separating.tests)
    best = SO.best_separating_cover(hand, 2)
    assert best.proven and S.unseparated_pairs(hand, best.tests) == 2
    double = SO.most_double_covered(hand, 3)
    assert double.proven and S.covers(hand, double.tests) and len(double.tests) <= 3


class _Fake:
    def __init__(self, status, x):
        self.status, self.x = status, x


def test_solver_states_without_proof(hand):
    rows = S.cover_rows(hand)
    assert SO.smallest_hitting(rows, solver=lambda *a, **k: _Fake(1, None)).state == SO.NOT_FOUND
    assert SO.smallest_hitting(rows, solver=lambda *a, **k: _Fake(4, None)).state == SO.NOT_FOUND       # nie „unlösbar“ ohne Status 2
    assert SO.smallest_hitting(rows, solver=lambda *a, **k: _Fake(2, None)).state == SO.INFEASIBLE
    full = [1.0] * 6
    assert SO.smallest_hitting(rows, solver=lambda *a, **k: _Fake(4, full)).state == SO.UNPROVEN
    assert SO.smallest_hitting(rows, solver=lambda *a, **k: _Fake(1, full)).state == SO.UNPROVEN
    assert not SO.smallest_hitting(rows, solver=lambda *a, **k: _Fake(0, [0.0] * 6)).proven              # Lösung, die nichts trifft, gilt nicht


def test_solver_uses_zero_gap_and_node_budget(hand):
    seen = {}

    def spy(*args, **kwargs):
        seen.update(kwargs["options"])
        return _Fake(1, None)

    SO.smallest_hitting(S.cover_rows(hand), node_limit=77, solver=spy)
    assert seen == {"mip_rel_gap": 0.0, "node_limit": 77}


def test_node_budget_that_is_too_small_is_reported_as_unproven():
    matrix = PR.make_program("B", 1).matrix
    small = SO.smallest_separating(matrix, 1)
    full = SO.smallest_separating(matrix, 20_000)
    assert full.proven and not small.proven
    assert small.tests is None or (S.separates(matrix, small.tests) and len(small.tests) >= len(full.tests))


# --- Zähler, Formeln, Rang -----------------------------------------------------------------------------------------------------------------

def test_counters_by_hand(hand):
    # t1, t6; t1 scheitert
    ef, ep, f, p = L.counters(hand[suite("t1", "t6")], np.array([True, False]))
    assert list(zip(ef, ep)) == [(1, 1), (1, 0), (0, 1), (1, 0), (1, 0)] and (f[0], p[0]) == (1, 1)


def test_formulas_by_hand():
    assert L.naish2(np.array(2), np.array(0), np.array(3), np.array(3)) == 2
    assert L.naish2(np.array(3), np.array(3), np.array(3), np.array(3)) == pytest.approx(9 / 4)
    assert L.ochiai(np.array(2), np.array(0), np.array(3), np.array(3)) == 2                       # Rangschlüssel ef²/(ef+ep)
    assert L.ochiai_value(2, 0, 3) == pytest.approx((2 / 3) ** 0.5)
    assert L.ochiai_value(3, 3, 3) == pytest.approx(0.5 ** 0.5)
    assert L.jaccard(np.array(2), np.array(1), np.array(3), np.array(3)) == pytest.approx(0.5)
    assert L.tarantula(np.array(2), np.array(1), np.array(4), np.array(2)) == pytest.approx((1 / 2) / (1 / 2 + 1 / 2))
    assert L.tarantula(np.array(1), np.array(0), np.array(3), np.array(0)) == 1 and L.tarantula(np.array(0), np.array(0), np.array(3), np.array(0)) == 0
    assert L.russelrao(np.array(2), np.array(5), np.array(3), np.array(3)) == 2


def test_formulas_never_divide_by_zero():
    zero = np.array(0)
    for name in L.FORMULAS:
        assert L.SCORE[name](zero, zero, zero, zero) == 0


def test_rank_counts_and_measures():
    greater, equal = L.rank_counts(np.array([0.5, 0.9, 0.5, 0.2]), 0)
    assert (greater, equal) == (1, 2)
    values = L.measures_from_counts(greater, equal, True, 4)
    assert values["rank"] == 2.5 and values["hit"] == 0 and values["alone"] == 0 and values["top3"] == 1
    nothing = L.measures_from_counts(0, 1, False, 4)
    assert nothing["rank"] == 2.5 and nothing["hit"] == 0.25 and nothing["alone"] == 0 and nothing["top3"] == pytest.approx(3 / 4)
    top = L.measures_from_counts(0, 1, True, 4)
    assert (top["rank"], top["hit"], top["alone"], top["top3"]) == (1, 1, 1, 1)
    assert L.measures_from_counts(2, 3, True, 9)["top3"] == pytest.approx(1 / 3)


def test_pattern_weights_sum_to_one():
    patterns = L.all_patterns(3)
    assert patterns.shape == (8, 3)
    assert L.pattern_weights(patterns, 0.7).sum() == pytest.approx(1)
    assert L.pattern_weights(patterns, [1.0, 0.0, 0.5]) @ patterns[:, 0] == pytest.approx(1)
    with pytest.raises(ValueError):
        L.all_patterns(L.EXACT_LIMIT + 1)


def test_fault_patterns_only_fail_executing_tests(hand):
    failed = L.fault_patterns(hand[suite("t1", "t5", "t6")], CLASSES.index("C"))
    assert failed.shape == (4, 3) and not failed[:, 0].any()


def test_hand_values_of_the_separating_and_covering_suites(hand):
    expected = {("t2", "t5"): Fraction(49, 500), ("t1", "t5"): Fraction(7, 50), ("t1", "t6"): Fraction(119, 500),
                ("t1", "t5", "t6"): Fraction(42, 125), ("t2", "t3", "t5"): Fraction(287, 500)}
    for chosen, value in expected.items():
        got = L.exact_measures(hand, suite(*chosen), (0.3,))[0.3]["alone"]
        assert got == pytest.approx(float(value), abs=1e-12), chosen


def test_at_q_zero_a_separating_suite_ranks_the_fault_first_by_construction(hand):
    values = L.exact_measures(hand, suite("t2", "t3", "t5"), (0.0,))[0.0]
    assert values == {"rank": 1.0, "hit": 1.0, "alone": 1.0, "top3": 1.0}


def test_second_measure_hand_example(hand):
    separating = L.exact_measures(hand, suite("t2", "t3", "t5"), (0.3,))[0.3]["rank"]
    covering = L.exact_measures(hand, suite("t1", "t5", "t6"), (0.3,))[0.3]["rank"]
    assert separating == pytest.approx(1.5832, abs=1e-9) and covering == pytest.approx(1.7232, abs=1e-9)
    hit = [L.exact_measures(hand, suite(*s), (0.3,))[0.3]["hit"] for s in (("t2", "t3", "t5"), ("t1", "t5", "t6"))]
    assert hit[0] - hit[1] == pytest.approx(0.098, abs=5e-4)


def test_groups_and_group_size(hand):
    assert names(L.column_groups(hand[suite("t1", "t6")])) == ["A", "BDE", "C"]
    assert names(L.column_groups(hand[suite("t2", "t5")])) == ["A", "BE", "CD"]
    assert L.mean_group_size(hand, suite("t1", "t6")) == pytest.approx((1 + 9 + 1) / 5)
    assert L.mean_group_size(hand, suite("t2", "t3", "t5")) == 1


def test_ranking_orders_by_suspicion(hand):
    failed = np.array([True, False, False])
    order = L.ranking(hand[suite("t2", "t3", "t5")], failed)
    assert [CLASSES[c] for c, _ in order][:3] == ["E", "B", "A"]


# --- zufällige Ausgänge und zwei Fehler -----------------------------------------------------------------------------------------------------

def test_one_run_gives_the_same_outcome_for_a_test_in_every_selection_and_a_larger_q_only_lets_failures_pass():
    import tfs_evaluation as ev

    program = PR.make_program("A", 0)
    world = ev.make_world("A", 0, 5)
    everything, _ = ev.run_outcomes(program.matrix, range(300), 1, 0.3, 0.0, world)
    part, _ = ev.run_outcomes(program.matrix, [7, 3, 250], 1, 0.3, 0.0, world)
    assert part.tolist() == [everything[7], everything[3], everything[250]]
    higher, _ = ev.run_outcomes(program.matrix, range(300), 1, 0.6, 0.0, world)
    assert not (higher & ~everything).any() and higher.sum() < everything.sum()
    alarmed, alarms = ev.run_outcomes(program.matrix, range(300), 1, 0.3, 0.1, world)
    assert alarms.any() and not (alarms & program.matrix[:, 1]).any() and (alarmed == (everything | alarms)).all()

def test_uniform_block_matches_single_draws():
    a, b = SplitMix64(99), SplitMix64(99)
    assert list(FA.uniform_block(a, 100)) == [b.random() for _ in range(100)]
    assert a.state == b.state


def test_outcomes_extremes(hand):
    cov = hand[suite("t1", "t5", "t6")]
    fault = CLASSES.index("D")
    assert FA.outcomes(cov, [fault], 0.0, 0.0, 3, SplitMix64(1)).tolist() == [[True, True, False]] * 3
    assert not FA.outcomes(cov, [fault], 1.0, 0.0, 3, SplitMix64(1)).any()
    assert FA.outcomes(cov, [fault], 1.0, 1.0, 3, SplitMix64(1)).tolist() == [[False, False, True]] * 3     # nur der Test ohne die Stelle: Fehlalarm


def test_outcomes_two_faults_fail_if_one_strikes(hand):
    cov = hand[suite("t2", "t6")]
    got = FA.outcomes(cov, [CLASSES.index("E"), CLASSES.index("C")], 0.0, 0.0, 2, SplitMix64(4))
    assert got.tolist() == [[True, True]] * 2


def test_pair_measures_hand_case():
    scores = np.array([1.0, 1.0, 0.5, 1.0])
    values = FA.pair_measure_values(scores, 0, 2, np.array(True))
    # beste der beiden Fehler: 1.0, gleichauf mit Klasse 1 und 3, davon 1 Fehler: erster Fehler an erwarteter Stelle (3 + 1)/2 = 2
    assert values["first_rank"] == 2 and values["one_top"] == pytest.approx(1 / 3) and values["both_ahead"] == 0
    both = FA.pair_measure_values(np.array([1.0, 0.2, 1.0, 0.1]), 0, 2, np.array(True))
    assert both["first_rank"] == 1 and both["one_top"] == 1 and both["both_ahead"] == 1
    none = FA.pair_measure_values(scores, 0, 2, np.array(False))
    assert none["first_rank"] == pytest.approx(5 / 3) and none["one_top"] == pytest.approx(0.5) and none["both_ahead"] == 0


def test_two_faults_nested_pair_looks_like_one_in_every_suite(hand):
    from itertools import combinations

    b, e = CLASSES.index("B"), CLASSES.index("E")
    assert FA.nested(hand, e, b) and not FA.nested(hand, b, e) and FA.nested_parent(hand, e) == [0, b]
    for size in range(1, 7):
        for chosen in combinations(range(6), size):
            cov = hand[list(chosen)]
            assert np.array_equal(FA.failing_pattern(cov, (b, e)), FA.failing_pattern(cov, (b,)))


def test_two_faults_look_like_one_in_the_separating_suite_but_not_in_the_pool(hand):
    d, e, a = (CLASSES.index(c) for c in "DEA")
    cov = hand[suite("t2", "t3", "t5")]
    assert FA.failing_pattern(cov, (d, e)).tolist() == FA.failing_pattern(cov, (a,)).tolist() == [True, True, True]
    assert (a,) in FA.same_pattern(cov, (d, e))
    assert (a,) not in FA.same_pattern(hand, (d, e))


def test_unique_pair_share(hand):
    pairs = [(0, 1), (3, 4)]
    cov = hand
    share = FA.unique_pair_share(cov, pairs)
    manual = sum(len(FA.same_pattern(cov, p)) == 0 for p in pairs) / 2
    assert share == manual
