"""Spektrumbasierte Fehlerlokalisierung: Zähler, Verdachtsformeln, Rang mit Gleichständen und die vier Maße, exakt über alle Ausgangsmuster.

Je Codestellenklasse zählen ef und ep die Tests der Auswahl, die sie ausführen und gescheitert bzw. bestanden sind; F und P die gescheiterten und bestandenen
Tests der Auswahl. Alle Werte werden mit EINER Division ganzer Zahlen gerechnet: gleiche Brüche ergeben dieselbe Gleitkommazahl, auf jeder Plattform.
Gleichstände werden deshalb ohne Toleranz verglichen. Für Ochiai ef / sqrt(F (ef + ep)) wird der Schlüssel ef² / (ef + ep) verglichen: F ist für alle Klassen gleich."""

import numpy as np

FORMULAS = ("naish2", "ochiai", "jaccard", "tarantula", "russelrao")
FORMULA_NAMES = {"naish2": "Naish2", "ochiai": "Ochiai", "jaccard": "Jaccard", "tarantula": "Tarantula", "russelrao": "Russel-Rao"}
CHAIN = ("naish2", "ochiai", "jaccard", "tarantula")
# Reihenfolge der Maße, überall gleich: Hauptmaß zuerst
MEASURES = ("rank", "hit", "alone", "top3")
EXACT_LIMIT = 16                       # so viele ausführende Tests je Fehlerklasse werden höchstens vollständig aufgezählt


def _divide(numerator, denominator) -> np.ndarray:
    """Elementweise Division; Nenner 0 ergibt 0."""
    numerator = np.asarray(numerator, dtype=float)
    denominator = np.asarray(denominator, dtype=float)
    return np.divide(numerator, denominator, out=np.zeros(np.broadcast(numerator, denominator).shape), where=denominator != 0)


def naish2(ef, ep, f, p):
    return _divide(ef * (p + 1) - ep, p + 1)


def ochiai(ef, ep, f, p):
    """Rangschlüssel zu Ochiai: ef² / (ef + ep)."""
    return _divide(ef * ef, ef + ep)


def jaccard(ef, ep, f, p):
    return _divide(ef, f + ep)


def tarantula(ef, ep, f, p):
    """(ef/F) / (ef/F + ep/P); ohne bestandene Tests zählt der Anteil der bestandenen als 0, ohne gescheiterte ist der Wert 0."""
    with_passed = _divide(ef * p, ef * p + ep * f)
    without_passed = (np.asarray(ef) > 0).astype(float)
    return np.where(np.asarray(p) > 0, with_passed, without_passed)


def russelrao(ef, ep, f, p):
    return np.asarray(ef, dtype=float) * np.ones(np.broadcast(ef, f).shape)


SCORE = {"naish2": naish2, "ochiai": ochiai, "jaccard": jaccard, "tarantula": tarantula, "russelrao": russelrao}


def ochiai_value(ef, ep, f):
    """Der Ochiai-Wert selbst (nur zur Anzeige)."""
    return _divide(ef, np.sqrt(np.asarray(f, dtype=float) * (np.asarray(ef) + np.asarray(ep))))


def counters(cov: np.ndarray, failed: np.ndarray):
    """cov: bool (Tests x Klassen) der Auswahl; failed: bool (..., Tests). Rückgabe (ef, ep, f, p) mit Form (..., Klassen) bzw. (..., 1)."""
    failed = np.asarray(failed)
    ef = np.rint(failed.astype(np.float32) @ cov.astype(np.float32)).astype(np.int64)
    f = failed.sum(axis=-1, keepdims=True).astype(np.int64)
    p = failed.shape[-1] - f
    ep = cov.sum(axis=0).astype(np.int64) - ef
    return ef, ep, f, p


def rank_counts(scores: np.ndarray, fault: int):
    """Wie viele Klassen liegen echt über der Fehlerklasse, wie viele haben genau ihren Wert (die Fehlerklasse selbst mitgezählt)."""
    own = scores[..., fault:fault + 1]
    return (scores > own).sum(axis=-1), (scores == own).sum(axis=-1)


def measures_from_counts(greater, equal, any_failed, classes: int) -> dict:
    """Die vier Maße je Ausgangsmuster. Ohne gescheiterten Test sind alle Klassen gleichauf.

    rank: erwartete Zahl zu prüfender Klassen bis zum Fehler (Gleichstände in zufälliger Reihenfolge); hit: Trefferchance beim Griff unter die höchsten Werte;
    alone: Fehlerklasse allein auf Platz 1; top3: Wahrscheinlichkeit, unter den ersten drei geprüften zu sein."""
    greater = np.where(any_failed, greater, 0)
    equal = np.where(any_failed, equal, classes)
    return {"rank": greater + (equal + 1) / 2,
            "hit": np.where(greater == 0, 1.0 / equal, 0.0),
            "alone": ((greater == 0) & (equal == 1) & any_failed).astype(float),
            "top3": np.clip((3 - greater) / equal, 0.0, 1.0)}


def all_patterns(count: int) -> np.ndarray:
    """Alle 2^count Ja-Nein-Muster als bool-Matrix."""
    if count > EXACT_LIMIT:
        raise ValueError(f"{count} Tests sind zu viele für die vollständige Aufzählung")
    return ((np.arange(1 << count)[:, None] >> np.arange(count)) & 1).astype(bool)


def pattern_weights(patterns: np.ndarray, probability) -> np.ndarray:
    """Wahrscheinlichkeit jedes Musters, wenn Eintrag i mit Wahrscheinlichkeit probability[i] wahr ist (unabhängig)."""
    probability = np.broadcast_to(np.asarray(probability, dtype=float), patterns.shape[1:])
    return np.prod(np.where(patterns, probability, 1.0 - probability), axis=1)


def fault_patterns(cov: np.ndarray, fault: int) -> np.ndarray:
    """Alle möglichen Ausgänge, wenn genau diese Klasse fehlerhaft ist: Nur Tests, die sie ausführen, können scheitern. Form (2^m, Tests)."""
    executing = np.flatnonzero(cov[:, fault])
    sub = all_patterns(len(executing))
    failed = np.zeros((len(sub), cov.shape[0]), dtype=bool)
    failed[:, executing] = sub
    return failed


def exact_fault_measures(cov: np.ndarray, fault: int, qs, formula: str = "ochiai") -> dict:
    """Die vier Maße für eine Fehlerklasse, exakt über alle Ausgangsmuster; je q ein Wörterbuch. q = Wahrscheinlichkeit, dass ein ausführender Test trotzdem besteht."""
    failed = fault_patterns(cov, fault)
    ef, ep, f, p = counters(cov, failed)
    scores = SCORE[formula](ef, ep, f, p)
    greater, equal = rank_counts(scores, fault)
    values = measures_from_counts(greater, equal, f[:, 0] > 0, cov.shape[1])
    executing = np.flatnonzero(cov[:, fault])
    sub = failed[:, executing]
    result = {}
    for q in qs:
        weight = pattern_weights(sub, 1.0 - q)
        result[q] = {name: float(weight @ values[name]) for name in MEASURES}
    return result


def exact_measures(matrix: np.ndarray, suite, qs, formula: str = "ochiai") -> dict:
    """Mittel der vier Maße über alle Klassen als Fehlerstelle (jede gleich wahrscheinlich), exakt über alle Ausgangsmuster."""
    cov = matrix[list(suite)]
    classes = cov.shape[1]
    total = {q: {name: 0.0 for name in MEASURES} for q in qs}
    for fault in range(classes):
        values = exact_fault_measures(cov, fault, qs, formula)
        for q in qs:
            for name in MEASURES:
                total[q][name] += values[q][name]
    return {q: {name: total[q][name] / classes for name in MEASURES} for q in qs}


def mean_measures(matrix: np.ndarray, suites, qs, formula: str = "ochiai") -> dict:
    """Mittel von exact_measures über mehrere Auswahlen derselben Regel."""
    per = [exact_measures(matrix, s, qs, formula) for s in suites]
    return {q: {name: sum(v[q][name] for v in per) / len(per) for name in MEASURES} for q in qs}


def column_groups(cov: np.ndarray) -> list[list[int]]:
    """Klassen mit gleicher Spalte in der Auswahl (kein Ausgang dieser Tests kann sie trennen)."""
    groups: dict[bytes, list[int]] = {}
    for c in range(cov.shape[1]):
        groups.setdefault(cov[:, c].tobytes(), []).append(c)
    return list(groups.values())


def mean_group_size(matrix: np.ndarray, suite) -> float:
    """Größe der Gruppe mit gleicher Spalte wie die Fehlerklasse, Mittel über alle Klassen als Fehlerstelle."""
    groups = column_groups(matrix[list(suite)])
    return sum(len(g) ** 2 for g in groups) / matrix.shape[1]


def ranking(cov: np.ndarray, failed: np.ndarray, formula: str = "ochiai") -> list[tuple[int, float]]:
    """Klassen mit ihrem Rangschlüssel, höchster Verdacht zuerst; bei Gleichstand kleinere Nummer zuerst (nur die Anzeigereihenfolge)."""
    ef, ep, f, p = counters(cov, failed)
    scores = SCORE[formula](ef, ep, f, p)
    return sorted(((c, float(scores[c])) for c in range(cov.shape[1])), key=lambda item: (-item[1], item[0]))
