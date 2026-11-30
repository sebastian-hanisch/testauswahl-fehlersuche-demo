"""Auswahlaufgaben als ganzzahlige Programme für HiGHS (scipy.optimize.milp) mit Knotenbudget statt Zeitlimit.

„bewiesen“ heißt: Status 0 bei relativer Lücke 0. Ist das Knotenbudget erschöpft, wird die beste gefundene Auswahl als nicht bewiesen gemeldet; ohne gefundene
Auswahl heißt es „im Budget nicht gefunden“, nie „unlösbar“."""

from dataclasses import dataclass

import numpy as np

from tfs_select import covers, cover_rows, pair_rows, separates, separating_rows

PROVEN, UNPROVEN, NOT_FOUND, INFEASIBLE = "bewiesen", "nicht bewiesen", "im Budget nicht gefunden", "unlösbar"


@dataclass(frozen=True)
class Choice:
    tests: tuple[int, ...] | None      # gewählte Tests (Nummern im Vorrat, aufsteigend); None ohne Lösung
    state: str
    status: int | None

    @property
    def proven(self) -> bool:
        return self.state == PROVEN


def _solve(cost, constraints, integrality, upper, node_limit, solver=None):
    from scipy import optimize

    milp = optimize.milp if solver is None else solver
    options = {"mip_rel_gap": 0.0}
    if node_limit is not None:
        options["node_limit"] = int(node_limit)
    return milp(cost, constraints=constraints, integrality=integrality, bounds=optimize.Bounds(0, upper), options=options)


def _state(res, tests) -> str:
    if res.status == 2:
        return INFEASIBLE
    if tests is None:
        return NOT_FOUND
    return PROVEN if res.status == 0 else UNPROVEN


def _chosen(res, count: int):
    if res.x is None:
        return None
    return [int(i) for i in np.flatnonzero(np.asarray(res.x[:count]) > 0.5)]


def smallest_hitting(rows: np.ndarray, node_limit: int | None = None, order=None, solver=None) -> Choice:
    """Kleinste Testauswahl, die jede Zeile trifft (Zeilen x Tests, bool). `order` vertauscht die Spalten (ein anderer Weg des Lösers zu gleich kleinen Lösungen)."""
    from scipy import optimize, sparse

    count = rows.shape[1]
    columns = np.arange(count) if order is None else np.asarray(order)
    matrix = sparse.csr_matrix(rows[:, columns], dtype=float)
    res = _solve(np.ones(count), optimize.LinearConstraint(matrix, lb=1), np.ones(count), np.ones(count), node_limit, solver)
    picked = _chosen(res, count)
    if picked is not None:
        picked = sorted(int(columns[i]) for i in picked)
        if not rows[:, picked].any(axis=1).all():
            picked = None
    return Choice(None if picked is None else tuple(picked), _state(res, picked), int(res.status))


def smallest_cover(matrix: np.ndarray, node_limit: int | None = None, order=None) -> Choice:
    """Kleinste Überdeckung: jede Klasse mindestens einmal ausgeführt."""
    return smallest_hitting(cover_rows(matrix), node_limit, order)


def smallest_separating(matrix: np.ndarray, node_limit: int | None = None, order=None) -> Choice:
    """Kleinste trennende Auswahl: jede Klasse mindestens einmal und für jedes Klassenpaar ein Test, der genau eine der beiden ausführt."""
    choice = smallest_hitting(separating_rows(matrix), node_limit, order)
    if choice.tests is not None and not separates(matrix, choice.tests):
        return Choice(None, NOT_FOUND, choice.status)
    return choice


def best_separating_cover(matrix: np.ndarray, size: int, node_limit: int | None = None) -> Choice:
    """Unter den Überdeckungen mit höchstens `size` Tests eine mit den meisten getrennten Klassenpaaren (Zielgröße: getrennte Paare)."""
    from scipy import optimize, sparse

    tests, classes = matrix.shape
    pairs = pair_rows(matrix)
    n_pairs = len(pairs)
    cover = sparse.hstack([sparse.csr_matrix(cover_rows(matrix), dtype=float), sparse.csr_matrix((classes, n_pairs))])
    link = sparse.hstack([-sparse.csr_matrix(pairs, dtype=float), sparse.identity(n_pairs)])
    limit = sparse.csr_matrix(np.concatenate([np.ones(tests), np.zeros(n_pairs)])[None, :])
    cost = np.concatenate([np.zeros(tests), -np.ones(n_pairs)])
    constraints = [optimize.LinearConstraint(cover, lb=1), optimize.LinearConstraint(link, ub=0), optimize.LinearConstraint(limit, ub=size)]
    res = _solve(cost, constraints, np.concatenate([np.ones(tests), np.zeros(n_pairs)]), np.ones(tests + n_pairs), node_limit)
    picked = _chosen(res, tests)
    if picked is not None and not (covers(matrix, picked) and len(picked) <= size):
        picked = None
    return Choice(None if picked is None else tuple(picked), _state(res, picked), int(res.status))


def most_double_covered(matrix: np.ndarray, size: int, node_limit: int | None = None) -> Choice:
    """Gegner „zweifach abdecken“: höchstens `size` Tests, jede Klasse mindestens einmal, möglichst viele mindestens zweimal."""
    from scipy import optimize, sparse

    tests, classes = matrix.shape
    base = sparse.csr_matrix(cover_rows(matrix), dtype=float)
    cover = sparse.hstack([base, sparse.csr_matrix((classes, classes))])
    link = sparse.hstack([-base, sparse.identity(classes)])
    limit = sparse.csr_matrix(np.concatenate([np.ones(tests), np.zeros(classes)])[None, :])
    cost = np.concatenate([np.zeros(tests), -np.ones(classes)])
    constraints = [optimize.LinearConstraint(cover, lb=1), optimize.LinearConstraint(link, ub=0), optimize.LinearConstraint(limit, ub=size)]
    res = _solve(cost, constraints, np.concatenate([np.ones(tests), np.zeros(classes)]), np.concatenate([np.ones(tests), 2 * np.ones(classes)]), node_limit)
    picked = _chosen(res, tests)
    if picked is not None and not (covers(matrix, picked) and len(picked) <= size):
        picked = None
    return Choice(None if picked is None else tuple(picked), _state(res, picked), int(res.status))
