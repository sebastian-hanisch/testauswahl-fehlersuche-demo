"""Orakel: Auswahlen gegen alle Teilmengen kleiner Vorräte, die exakten Maße gegen eine Aufzählung mit Brüchen, Formeln und Rangsatz gegen exakte Brüche,
Muster gegen vollständige Suche. Jeweils ein anderer Rechenweg als im Kern."""

import random
from fractions import Fraction
from itertools import combinations, product

import numpy as np
import pytest

import tfs_faults as FA
import tfs_localize as L
import tfs_programs as PR
import tfs_select as S
import tfs_solver as SO
from conftest import ORDER, brute_measures, exact_value, hand_matrix


def random_matrix(seed: int, tests: int = 9, classes: int = 6):
    """Kleine Zufallsmatrix mit paarweise verschiedenen Spalten ungleich null (eigener Generator aus random)."""
    rnd = random.Random(seed)
    while True:
        matrix = np.array([[rnd.random() < rnd.choice((0.3, 0.5)) for _ in range(classes)] for _ in range(tests)])
        if matrix.any(axis=0).all() and len({matrix[:, c].tobytes() for c in range(classes)}) == classes:
            return matrix


def smallest_size(matrix, condition):
    for size in range(1, len(matrix) + 1):
        if any(condition(matrix, c) for c in combinations(range(len(matrix)), size)):
            return size
    return None


@pytest.mark.parametrize("block", range(3))
def test_selections_against_all_subsets(block):
    for seed in range(block * 20, block * 20 + 20):
        matrix = random_matrix(seed)
        cover = SO.smallest_cover(matrix)
        assert cover.proven and len(cover.tests) == smallest_size(matrix, S.covers)
        separating = SO.smallest_separating(matrix)
        expected = smallest_size(matrix, S.separates)
        assert separating.proven and len(separating.tests) == expected
        assert expected >= max(len(cover.tests), S.lower_bound_separating(matrix.shape[1]))
        size = len(cover.tests)
        fewest_open = min(S.unseparated_pairs(matrix, c) for c in combinations(range(len(matrix)), size) if S.covers(matrix, c))
        best = SO.best_separating_cover(matrix, size)
        assert best.proven and S.unseparated_pairs(matrix, best.tests) == fewest_open
        double = SO.most_double_covered(matrix, expected)
        most = max((matrix[list(c)].sum(axis=0) >= 2).sum() for c in combinations(range(len(matrix)), expected) if S.covers(matrix, c))
        assert double.proven and (matrix[list(double.tests)].sum(axis=0) >= 2).sum() == most


def test_solver_stays_on_real_programs_within_the_pool():
    for art in PR.ARTS:
        program = PR.make_program(art, 5)
        cover = SO.smallest_cover(program.matrix)
        assert S.covers(program.matrix, cover.tests)
        # keine einzelne Auswahl mit einem Test weniger deckt alles ab (für kleine Überdeckungen vollständig geprüft)
        if len(cover.tests) <= 3:
            assert not any(S.covers(program.matrix, c) for c in combinations(range(300), len(cover.tests) - 1))


@pytest.mark.parametrize("formula", L.FORMULAS)
def test_exact_measures_against_fraction_enumeration(formula):
    for seed in range(12):
        matrix = random_matrix(seed, tests=6, classes=5)
        rnd = random.Random(seed + 1000)
        suite = rnd.sample(range(6), rnd.randint(2, 5))
        cov = matrix[suite]
        for q in (Fraction(0), Fraction(3, 10), Fraction(1, 2)):
            expected = brute_measures(cov, range(cov.shape[1]), q, formula)
            got = L.exact_measures(matrix, suite, (float(q),), formula)[float(q)]
            for name, value in zip(("rank", "hit", "alone", "top3"), expected):
                assert got[name] == pytest.approx(float(value), abs=1e-12), (seed, q, name)


def test_float_scores_order_exactly_like_the_fractions():
    """Eine Division ganzer Zahlen je Wert: gleich genau dann, wenn die Brüche gleich sind, und in derselben Reihenfolge."""
    for f, p in product(range(0, 9), range(0, 9)):
        counters = [(ef, ep) for ef in range(f + 1) for ep in range(p + 1)]
        ef = np.array([c[0] for c in counters])
        ep = np.array([c[1] for c in counters])
        for name in L.FORMULAS:
            floats = L.SCORE[name](ef, ep, np.array(f), np.array(p))
            exact = [exact_value(name, a, b, f, p) for a, b in counters]
            order = np.sign(floats[:, None] - floats[None, :])
            expected = np.array([[(x > y) - (x < y) for y in exact] for x in exact])
            assert np.array_equal(order, expected), (name, f, p)


def test_rank_chain_theorem_for_all_counters_up_to_20():
    """Fehlerstelle ef = F (genau ein Fehler, nur ausführende Tests scheitern, mindestens ein Test scheitert): Naish2, Ochiai, Jaccard, Tarantula.
    Für jede andere Stelle sind die Mengen „liegt über“ und „liegt nicht darunter“ geschachtelt."""
    cases = 0
    for f in range(1, 21):
        for p in range(0, 21):
            ef = np.repeat(np.arange(f + 1), p + 1)
            ep = np.tile(np.arange(p + 1), f + 1)
            for own_ep in range(p + 1):
                signs = []
                for name in L.CHAIN:
                    scores = L.SCORE[name](ef, ep, np.array(f), np.array(p))
                    own = L.SCORE[name](np.array(f), np.array(own_ep), np.array(f), np.array(p))
                    signs.append(np.sign(scores - own))
                for first, second in zip(signs, signs[1:]):
                    assert (first <= second).all(), (f, p, own_ep)
                cases += len(ef)
    assert cases > 500_000


def test_rank_chain_on_random_programs_without_false_alarms():
    for art in PR.ARTS:
        program = PR.make_program(art, 11)
        cov = program.matrix[list(range(40))]
        rng = random.Random(art)
        for fault in range(program.classes):
            executing = np.flatnonzero(cov[:, fault])
            for _ in range(30):
                failed = np.zeros(40, dtype=bool)
                failed[executing] = [rng.random() < 0.7 for _ in executing]
                if not failed.any():
                    continue
                ef, ep, f, p = L.counters(cov, failed)
                ranks = [L.measures_from_counts(*L.rank_counts(L.SCORE[n](ef, ep, f, p), fault), True, program.classes)["rank"] for n in L.CHAIN]
                assert all(a <= b for a, b in zip(ranks, ranks[1:]))


def _rank(formula, cov, failed, fault):
    ef, ep, f, p = L.counters(cov, np.array(failed, dtype=bool))
    return L.measures_from_counts(*L.rank_counts(L.SCORE[formula](ef, ep, f, p), fault), True, cov.shape[1])["rank"]


def test_counterexample_with_a_false_alarm_reverses_naish2_and_ochiai():
    hand = hand_matrix()                       # Fehler in E, ganzer Vorrat, t1 und t2 scheitern, t6 scheitert falsch
    failed = [t in ("t1", "t2", "t6") for t in ORDER]
    assert _rank("ochiai", hand, failed, 4) < _rank("naish2", hand, failed, 4)
    assert exact_value("naish2", 3, 3, 3, 3) == Fraction(9, 4) > exact_value("naish2", 2, 0, 3, 3)
    assert exact_value("ochiai", 2, 0, 3, 3) == Fraction(2, 3) > exact_value("ochiai", 3, 3, 3, 3)


def test_no_formula_beats_all_others_russel_rao_example():
    hand = hand_matrix()
    only_t1 = [t == "t1" for t in ORDER]       # Fehler in B
    assert _rank("russelrao", hand, only_t1, 1) == 2.5 < _rank("naish2", hand, only_t1, 1) == 3
    first_two = [t in ("t1", "t2") for t in ORDER]      # Fehler in E
    assert _rank("naish2", hand, first_two, 4) < _rank("russelrao", hand, first_two, 4)


def test_equal_columns_give_equal_scores_in_every_formula():
    rnd = random.Random(5)
    for seed in range(40):
        matrix = random_matrix(seed, tests=7, classes=5)
        doubled = np.column_stack([matrix, matrix[:, 2]])
        failed = np.array([rnd.random() < 0.5 for _ in range(7)])
        ef, ep, f, p = L.counters(doubled, failed)
        for name in L.FORMULAS:
            scores = L.SCORE[name](ef, ep, f, p)
            assert scores[2] == scores[5]


def test_renumbering_tests_and_classes_changes_only_names():
    for seed in range(20):
        matrix = random_matrix(seed, tests=7, classes=5)
        suite = [0, 2, 3, 6]
        base = L.exact_measures(matrix, suite, (0.3,))[0.3]
        permuted = matrix[:, [4, 1, 0, 3, 2]]
        again = L.exact_measures(permuted, list(reversed(suite)), (0.3,))[0.3]
        for name in L.MEASURES:
            assert base[name] == pytest.approx(again[name], abs=1e-12)
        assert L.mean_group_size(matrix, suite) == pytest.approx(L.mean_group_size(permuted, suite[::-1]))


def test_an_additional_test_never_enlarges_a_group():
    for seed in range(60):
        matrix = random_matrix(seed, tests=8, classes=6)
        rnd = random.Random(seed)
        suite = rnd.sample(range(8), 3)
        extra = rnd.choice([t for t in range(8) if t not in suite])
        before = {c: len(g) for g in L.column_groups(matrix[suite]) for c in g}
        after = {c: len(g) for g in L.column_groups(matrix[suite + [extra]]) for c in g}
        assert all(after[c] <= before[c] for c in before)


def test_separating_suites_rank_the_fault_first_when_failures_are_certain():
    for art in PR.ARTS:
        for seed in range(3):
            program = PR.make_program(art, seed)
            suite = S.greedy_separating(program.matrix, __import__("tfs_rng").SplitMix64(seed))
            values = L.exact_measures(program.matrix, suite, (0.0,))[0.0]
            assert values == {"rank": 1.0, "hit": 1.0, "alone": 1.0, "top3": 1.0}


def test_exact_two_fault_measures_against_fraction_enumeration():
    """Ein Test mit c ausgeführten Fehlern scheitert mit 1 - q^c; gegen die Aufzählung aller Ausgangsvektoren mit Brüchen."""
    for seed in range(10):
        matrix = random_matrix(seed, tests=5, classes=5)
        cov = matrix[[0, 1, 2, 3, 4]]
        a, b = 1, 3
        q = Fraction(3, 10)
        totals = [Fraction(0)] * 3
        for failed in product((0, 1), repeat=5):
            weight = Fraction(1)
            for t, value in enumerate(failed):
                hits = int(cov[t, a]) + int(cov[t, b])
                prob = 1 - q ** hits if hits else Fraction(0)
                weight *= prob if value else 1 - prob
            if not weight:
                continue
            f = sum(failed)
            p = 5 - f
            if f:
                values = []
                for c in range(5):
                    ef = sum(1 for t in range(5) if cov[t, c] and failed[t])
                    ep = sum(1 for t in range(5) if cov[t, c] and not failed[t])
                    values.append(exact_value("ochiai", ef, ep, f, p))
                best = max(values[a], values[b])
                greater = sum(v > best for v in values)
                equal = sum(v == best for v in values)
                holders = (values[a] == best) + (values[b] == best)
                both = all(min(values[a], values[b]) > values[c] for c in range(5) if c not in (a, b))
            else:
                greater, equal, holders, both = 0, 5, 2, False
            # erwartete Stelle des ersten der Fehler in der Gleichstandsgruppe: Mittel über alle Reihenfolgen
            first = _expected_first(equal, holders)
            totals[0] += weight * (greater + first)
            totals[1] += weight * (Fraction(holders, equal) if greater == 0 else 0)
            totals[2] += weight * int(both)
        got = FA.exact_pair_measures(cov, a, b, (0.3,))[0.3]
        for name, value in zip(FA.PAIR_MEASURES, totals):
            assert got[name] == pytest.approx(float(value), abs=1e-12), (seed, name)


def _expected_first(group: int, special: int) -> Fraction:
    """Erwartete erste Position eines von `special` besonderen Einträgen unter `group` in zufälliger Reihenfolge (alle Positionsmengen aufgezählt)."""
    positions = list(combinations(range(1, group + 1), special))
    return Fraction(sum(min(c) for c in positions), len(positions))


def test_same_pattern_against_all_fault_sets():
    for seed in range(40):
        matrix = random_matrix(seed, tests=6, classes=6)
        rnd = random.Random(seed)
        cov = matrix[rnd.sample(range(6), 3)]
        sets = [(c,) for c in range(6)] + list(combinations(range(6), 2))
        pattern = {s: tuple(any(cov[t, c] for c in s) for t in range(3)) for s in sets}
        for s in sets:
            expected = sorted(o for o in sets if o != s and pattern[o] == pattern[s])
            assert sorted(FA.same_pattern(cov, s)) == expected


def test_lower_bound_is_never_beaten():
    for seed in range(40):
        matrix = random_matrix(seed, tests=9, classes=7)
        assert not any(S.separates(matrix, c) for c in combinations(range(9), S.lower_bound_separating(7) - 1))
