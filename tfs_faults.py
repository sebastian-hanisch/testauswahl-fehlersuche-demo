"""Zufällige Ausgänge (mit Fehlalarmen), zwei Fehler zugleich und Muster, die mehrere Fehlermengen erzeugen."""

import numpy as np

from tfs_localize import SCORE, all_patterns, counters, measures_from_counts, pattern_weights, rank_counts
from tfs_rng import MASK, SplitMix64

_GAMMA = 0x9E3779B97F4A7C15
PAIR_MEASURES = ("first_rank", "one_top", "both_ahead")


def uniform_block(rng: SplitMix64, count: int) -> np.ndarray:
    """`count` gleichverteilte Zahlen in [0, 1) als Block: bitgleich zu `count` Aufrufen von `rng.random()`, der Zustand rückt genauso weit vor."""
    states = np.uint64(rng.state) + np.arange(1, count + 1, dtype=np.uint64) * np.uint64(_GAMMA)
    z = (states ^ (states >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    z = z ^ (z >> np.uint64(31))
    rng.state = (rng.state + count * _GAMMA) & MASK
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def outcomes(cov: np.ndarray, faults, q: float, r: float, draws: int, rng: SplitMix64) -> np.ndarray:
    """`draws` Ausgänge (draws x Tests). Je Test und ausgeführtem Fehler schlägt der Fehler mit Wahrscheinlichkeit 1 - q zu; ein Test ohne Fehlerausführung
    scheitert mit der Fehlalarm-Wahrscheinlichkeit r."""
    faults = list(faults)
    tests = cov.shape[0]
    executed = cov[:, faults]                                                   # Tests x Fehler
    strikes = uniform_block(rng, draws * tests * len(faults)).reshape(draws, tests, len(faults)) >= q
    failed = (strikes & executed[None, :, :]).any(axis=2)
    if r > 0:
        alarm = uniform_block(rng, draws * tests).reshape(draws, tests) < r
        failed |= alarm & ~executed.any(axis=1)[None, :]
    return failed


def sampled_formula_ranks(cov: np.ndarray, fault: int, q: float, r: float, draws: int, rng: SplitMix64, formulas) -> dict:
    """Je Formel die Maße aller Ziehungen (Arrays der Länge `draws`) für eine Fehlerklasse; alle Formeln sehen dieselben Ausgänge."""
    failed = outcomes(cov, [fault], q, r, draws, rng)
    ef, ep, f, p = counters(cov, failed)
    result = {}
    for formula in formulas:
        greater, equal = rank_counts(SCORE[formula](ef, ep, f, p), fault)
        result[formula] = measures_from_counts(greater, equal, f[:, 0] > 0, cov.shape[1])
    return result


# --- zwei Fehler -------------------------------------------------------------------------------------------------------------------------------

def pair_measure_values(scores: np.ndarray, a: int, b: int, any_failed: np.ndarray) -> dict:
    """Maße je Ausgang für zwei Fehler. first_rank: erwartete Zahl zu prüfender Klassen bis zum ERSTEN der beiden Fehler (Gleichstände zufällig);
    one_top: Trefferchance beim Griff unter die höchsten Werte auf einen der beiden; both_ahead: beide echt über allen anderen."""
    classes = scores.shape[-1]
    sa, sb = scores[..., a], scores[..., b]
    best = np.maximum(sa, sb)[..., None]
    greater = (scores > best).sum(axis=-1)
    equal = (scores == best).sum(axis=-1)
    holders = (sa == best[..., 0]).astype(int) + (sb == best[..., 0]).astype(int)
    greater = np.where(any_failed, greater, 0)
    equal = np.where(any_failed, equal, classes)
    holders = np.where(any_failed, holders, 2)
    others = scores.copy()
    others[..., a] = -np.inf
    others[..., b] = -np.inf
    both = (np.minimum(sa, sb) > others.max(axis=-1)) & any_failed
    return {"first_rank": greater + (equal + 1) / (holders + 1), "one_top": np.where(greater == 0, holders / equal, 0.0), "both_ahead": both.astype(float)}


def exact_pair_measures(cov: np.ndarray, a: int, b: int, qs, formula: str = "ochiai") -> dict:
    """Zwei Fehler, exakt über alle Ausgangsmuster: Ein Test mit c ausgeführten Fehlern scheitert mit Wahrscheinlichkeit 1 - q^c."""
    hits = cov[:, a].astype(int) + cov[:, b].astype(int)
    executing = np.flatnonzero(hits)
    sub = all_patterns(len(executing))
    failed = np.zeros((len(sub), cov.shape[0]), dtype=bool)
    failed[:, executing] = sub
    ef, ep, f, p = counters(cov, failed)
    values = pair_measure_values(SCORE[formula](ef, ep, f, p), a, b, f[:, 0] > 0)
    result = {}
    for q in qs:
        weight = pattern_weights(sub, 1.0 - np.power(float(q), hits[executing]))
        result[q] = {name: float(weight @ values[name]) for name in PAIR_MEASURES}
    return result


def sampled_pair_measures(cov: np.ndarray, a: int, b: int, q: float, draws: int, rng: SplitMix64, formula: str = "ochiai") -> dict:
    """Wie exact_pair_measures, aber mit `draws` gezogenen Ausgängen (für große Auswahlen)."""
    failed = outcomes(cov, [a, b], q, 0.0, 1 if q == 0 else draws, rng)
    ef, ep, f, p = counters(cov, failed)
    values = pair_measure_values(SCORE[formula](ef, ep, f, p), a, b, f[:, 0] > 0)
    return {name: float(values[name].mean()) for name in PAIR_MEASURES}


def failing_pattern(cov: np.ndarray, faults) -> np.ndarray:
    """Ausgänge bei sicher scheiternden Tests (q = 0): ein Test scheitert genau dann, wenn er mindestens einen der Fehler ausführt."""
    return cov[:, list(faults)].any(axis=1)


def signatures(cov: np.ndarray) -> dict:
    """Muster (q = 0) -> alle Fehlermengen mit einer oder zwei Klassen, die es erzeugen."""
    classes = cov.shape[1]
    result: dict[bytes, list[tuple[int, ...]]] = {}
    for a in range(classes):
        result.setdefault(np.packbits(cov[:, a]).tobytes(), []).append((a,))
    for a in range(classes):
        both = cov[:, a:a + 1] | cov
        for b in range(a + 1, classes):
            result.setdefault(np.packbits(both[:, b]).tobytes(), []).append((a, b))
    return result


def same_pattern(cov: np.ndarray, faults) -> list[tuple[int, ...]]:
    """Alle anderen Fehlermengen mit höchstens zwei Klassen, die bei q = 0 dieselben Ausgänge erzeugen."""
    wanted = tuple(sorted(faults))
    key = np.packbits(failing_pattern(cov, wanted)).tobytes()
    return [s for s in signatures(cov).get(key, []) if s != wanted]


def unique_pair_share(cov: np.ndarray, pairs) -> float:
    """Anteil der Klassenpaare, deren Muster (q = 0) keine andere Fehlermenge mit höchstens zwei Klassen erzeugt."""
    table = signatures(cov)
    unique = sum(len(table[np.packbits(failing_pattern(cov, pair)).tobytes()]) == 1 for pair in pairs)
    return unique / len(pairs)


def nested(matrix: np.ndarray, child: int, parent: int) -> bool:
    """Jeder Test des Vorrats mit `child` führt auch `parent` aus. Dann sieht {child, parent} bei q = 0 in jeder Testauswahl aus wie {parent} allein."""
    return bool((matrix[:, child] <= matrix[:, parent]).all())


def nested_parent(matrix: np.ndarray, child: int) -> list[int]:
    return [c for c in range(matrix.shape[1]) if c != child and nested(matrix, child, c)]
