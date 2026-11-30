"""Auswahlregeln ohne Löser: Anforderungszeilen, gierige trennende Auswahl und die Gegner gleicher Größe.

Eine Auswahl ist eine Liste von Testnummern im Vorrat; die Matrix ist bool (Tests x Klassen). Gleichstände entscheidet ein übergebener SplitMix64-Generator."""

import numpy as np

from tfs_rng import SplitMix64


def cover_rows(matrix: np.ndarray) -> np.ndarray:
    """Eine Zeile je Klasse: welche Tests sie ausführen."""
    return matrix.T


def pair_rows(matrix: np.ndarray) -> np.ndarray:
    """Eine Zeile je Klassenpaar: welche Tests genau eine der beiden ausführen (sie trennen)."""
    i, j = np.triu_indices(matrix.shape[1], 1)
    return (matrix[:, i] ^ matrix[:, j]).T


def separating_rows(matrix: np.ndarray) -> np.ndarray:
    """Anforderungen des Testmengenproblems: jede Klasse ausführen und jedes Klassenpaar trennen."""
    return np.vstack([cover_rows(matrix), pair_rows(matrix)])


def covers(matrix: np.ndarray, suite) -> bool:
    return bool(matrix[list(suite)].any(axis=0).all())


def separates(matrix: np.ndarray, suite) -> bool:
    """Jede Klasse wird ausgeführt, und keine zwei haben in der Auswahl dieselbe Spalte."""
    sub = matrix[list(suite)]
    return bool(sub.any(axis=0).all()) and len({sub[:, c].tobytes() for c in range(sub.shape[1])}) == sub.shape[1]


def unseparated_pairs(matrix: np.ndarray, suite) -> int:
    """Zahl der Klassenpaare, die in der Auswahl dieselbe Spalte haben."""
    return int((~pair_rows(matrix)[:, list(suite)].any(axis=1)).sum())


def lower_bound_separating(classes: int) -> int:
    """Mindestens ceil(log2(K + 1)) Tests: K Klassen brauchen K verschiedene Spalten ungleich null."""
    return classes.bit_length()


def pick_best(scores, forbidden, rng: SplitMix64) -> int:
    """Index mit dem größten Wert außerhalb von `forbidden`; Gleichstände gleichverteilt."""
    values = np.array(scores, dtype=np.int64)
    values[list(forbidden)] = np.iinfo(np.int64).min
    best = np.flatnonzero(values == values.max())
    return int(best[rng.below(len(best))])


def greedy_hitting(rows: np.ndarray, rng: SplitMix64) -> list[int]:
    """Gierig: immer der Test, der die meisten noch offenen Zeilen trifft."""
    open_rows = np.ones(len(rows), dtype=bool)
    suite: list[int] = []
    while open_rows.any():
        gain = rows[open_rows].sum(axis=0)
        best = pick_best(gain, suite, rng)
        if gain[best] == 0:
            raise ValueError("eine Zeile wird von keinem Test getroffen")
        suite.append(best)
        open_rows &= ~rows[:, best]
    return suite


def greedy_separating(matrix: np.ndarray, rng: SplitMix64) -> list[int]:
    """Gierig trennend: immer der Test, der die meisten noch offenen Anforderungen (Klassen und Klassenpaare) erfüllt. Nicht bewiesen kleinste."""
    return greedy_hitting(separating_rows(matrix), rng)


def most_diverse(matrix: np.ndarray, size: int, rng: SplitMix64) -> list[int]:
    """Verschiedenste Tests: erst einer mit den meisten Klassen, dann immer der mit dem größten Mindestabstand (Zahl verschiedener Klassen) zu den gewählten."""
    first = pick_best(matrix.sum(axis=1), [], rng)
    suite = [first]
    distance = (matrix ^ matrix[first]).sum(axis=1)
    while len(suite) < size:
        j = pick_best(distance, suite, rng)
        suite.append(j)
        distance = np.minimum(distance, (matrix ^ matrix[j]).sum(axis=1))
    return suite


def fill_rarest(matrix: np.ndarray, base, size: int, rng: SplitMix64) -> list[int]:
    """Seltenste mehrfach: zur Grundauswahl immer der Test, der die meisten der bisher am seltensten ausgeführten Klassen ausführt."""
    suite = list(base)
    while len(suite) < size:
        count = matrix[suite].sum(axis=0) if suite else np.zeros(matrix.shape[1], dtype=int)
        gain = matrix[:, count == count.min()].sum(axis=1)
        suite.append(pick_best(gain, suite, rng))
    return suite


def additional_coverage(matrix: np.ndarray, size: int, rng: SplitMix64) -> list[int]:
    """Zusätzliche Abdeckung mit Neustart: gierig die meisten noch nicht abgedeckten Klassen; ist alles abgedeckt, beginnt die Zählung neu."""
    uncovered = np.ones(matrix.shape[1], dtype=bool)
    suite: list[int] = []
    while len(suite) < size:
        gain = matrix[:, uncovered].sum(axis=1)
        gain[suite] = 0
        if gain.max() <= 0:
            uncovered[:] = True
            gain = matrix[:, uncovered].sum(axis=1)
            gain[suite] = 0
            if gain.max() <= 0:                                  # nur noch leere Tests: beliebig auffüllen
                suite.append(pick_best(gain, suite, rng))
                continue
        j = pick_best(gain, suite, rng)
        suite.append(j)
        uncovered &= ~matrix[j]
        if not uncovered.any():
            uncovered[:] = True
    return suite


def fill_random(matrix: np.ndarray, base, size: int, rng: SplitMix64) -> list[int]:
    """Grundauswahl plus zufällige weitere Tests."""
    suite = list(base)
    rest = [t for t in range(len(matrix)) if t not in set(suite)]
    for _ in range(size - len(suite)):
        suite.append(rest.pop(rng.below(len(rest))))
    return suite


def random_suite(matrix: np.ndarray, size: int, rng: SplitMix64) -> list[int]:
    return fill_random(matrix, [], size, rng)
