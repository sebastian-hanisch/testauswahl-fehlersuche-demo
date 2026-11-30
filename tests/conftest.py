"""Gemeinsame Hilfen: das kleine Handbeispiel-Programm und exakte Gegenrechnungen mit Brüchen (ohne Code der Demo).

Programm: A läuft immer; wenn x: B, darin wenn z: E; sonst C; wenn y: D. Die sechs möglichen Pfade sind t1 = ABDE, t2 = ABE, t3 = ABD, t4 = AB, t5 = ACD, t6 = AC."""

import sys
from fractions import Fraction
from itertools import product
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

CLASSES = "ABCDE"
PATHS = {"t1": "ABDE", "t2": "ABE", "t3": "ABD", "t4": "AB", "t5": "ACD", "t6": "AC"}
ORDER = ("t1", "t2", "t3", "t4", "t5", "t6")


def hand_matrix() -> np.ndarray:
    """6 Tests x 5 Klassen (A bis E)."""
    return np.array([[c in PATHS[t] for c in CLASSES] for t in ORDER])


def suite(*names) -> list[int]:
    return [ORDER.index(n) for n in names]


def exact_value(formula: str, ef: int, ep: int, f: int, p: int) -> Fraction:
    """Verdachtswert als exakter Bruch (Ochiai quadriert; die Reihenfolge ist dieselbe, weil alle Werte nicht negativ sind)."""
    if formula == "ochiai":
        return Fraction(ef * ef, f * (ef + ep)) if f and ef + ep else Fraction(0)
    if formula == "tarantula":
        a = Fraction(ef, f) if f else Fraction(0)
        b = Fraction(ep, p) if p else Fraction(0)
        return a / (a + b) if a + b else Fraction(0)
    if formula == "jaccard":
        return Fraction(ef, f + ep) if f + ep else Fraction(0)
    if formula == "naish2":
        return ef - Fraction(ep, p + 1)
    if formula == "russelrao":
        return Fraction(ef)
    raise ValueError(formula)


def fraction_counters(cov, failed):
    f = int(sum(failed))
    p = len(failed) - f
    result = []
    for c in range(cov.shape[1]):
        ef = sum(1 for t in range(cov.shape[0]) if cov[t, c] and failed[t])
        ep = sum(1 for t in range(cov.shape[0]) if cov[t, c] and not failed[t])
        result.append((ef, ep))
    return result, f, p


def brute_measures(cov, faults, q: Fraction, formula: str = "ochiai"):
    """Maße exakt mit Brüchen: Aufzählung aller Ausgangsvektoren aller Tests. Ein Fehler: (rank, hit, alone, top3) gemittelt über `faults`."""
    classes = cov.shape[1]
    totals = [Fraction(0)] * 4
    for fault in faults:
        for failed in product((0, 1), repeat=cov.shape[0]):
            weight = Fraction(1)
            for t, value in enumerate(failed):
                if cov[t, fault]:
                    weight *= (1 - q) if value else q
                elif value:
                    weight = Fraction(0)
            if not weight:
                continue
            counts, f, p = fraction_counters(cov, failed)
            if f:
                values = [exact_value(formula, ef, ep, f, p) for ef, ep in counts]
                greater = sum(v > values[fault] for v in values)
                equal = sum(v == values[fault] for v in values)
            else:
                greater, equal = 0, classes
            rank = greater + Fraction(equal + 1, 2)
            hit = Fraction(1, equal) if greater == 0 else Fraction(0)
            alone = Fraction(int(greater == 0 and equal == 1 and f > 0))
            top3 = max(Fraction(0), min(Fraction(1), Fraction(3 - greater, equal)))
            for i, value in enumerate((rank, hit, alone, top3)):
                totals[i] += weight * value
    return [t / len(faults) for t in totals]


@pytest.fixture
def hand():
    return hand_matrix()
