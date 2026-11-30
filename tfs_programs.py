"""Erfundene Programme dreier Bauarten und ihr Vorrat von 300 Tests.

Ein Test ist die Menge der Codestellen, die er ausführt (eine Zeile der Matrix). Stellen, deren Spalte im ganzen Vorrat gleich ist, bilden eine Klasse: Mit diesen
Tests sind sie grundsätzlich nicht trennbar. Gezählt wird immer in Klassen. Zufall kommt nur über einen übergebenen SplitMix64-Generator."""

from dataclasses import dataclass

import numpy as np

from tfs_rng import SplitMix64

POOL = 300
MIN_CLASSES, MAX_CLASSES = 12, 40
ARTS = ("A", "B", "C")
ART_NAMES = {"A": "A: strukturierter Ablaufgraph", "B": "B: Zustandsgraph mit Rücksprüngen", "C": "C: Funktionen mit gemeinsamen Hilfsfunktionen"}
_ART_OFFSET = {"A": 1, "B": 2, "C": 3}


def _between(rng: SplitMix64, low: int, high: int) -> int:
    """Ganzzahl von low bis high (beide eingeschlossen)."""
    return low + rng.below(high - low + 1)


def _uniform(rng: SplitMix64, low: float, high: float) -> float:
    return low + (high - low) * rng.random()


def sample(rng: SplitMix64, items, count: int) -> list:
    """`count` verschiedene Elemente, in zufälliger Reihenfolge (die ersten Schritte eines Fisher-Yates-Mischens)."""
    pool = list(items)
    for i in range(count):
        j = i + rng.below(len(pool) - i)
        pool[i], pool[j] = pool[j], pool[i]
    return pool[:count]


# --- Bauart A: strukturierter Ablaufgraph ------------------------------------------------------------------------------------------------------

def structure_a(rng: SplitMix64) -> tuple[list, int]:
    """Folge von Blöcken und Verzweigungen (Wenn mit und ohne Sonst, höchstens dreifach verschachtelt). Rückgabe (Programm, Zahl der Stellen)."""
    count = [0]

    def block() -> int:
        count[0] += 1
        return count[0] - 1

    def sequence(depth: int, length: int) -> list:
        parts = []
        for _ in range(length):
            w = rng.random()
            if depth < 3 and w < 0.45:
                p = _uniform(rng, 0.1, 0.9)
                then = sequence(depth + 1, _between(rng, 1, 2))
                other = sequence(depth + 1, _between(rng, 1, 2)) if rng.random() < 0.6 else []
                parts.append(("wenn", p, then, other))
            else:
                parts.append(("block", block()))
        return parts

    program = sequence(0, _between(rng, 5, 7))
    return program, count[0]


def run_a(program: list, rng: SplitMix64, visited: set) -> set:
    """Ein Pfad durch den Ablaufgraphen: an jeder Verzweigung wird gewürfelt."""
    for part in program:
        if part[0] == "block":
            visited.add(part[1])
        else:
            run_a(part[2] if rng.random() < part[1] else part[3], rng, visited)
    return visited


def tests_a(rng: SplitMix64) -> tuple[list, int]:
    program, count = structure_a(rng)
    return [run_a(program, rng, set()) for _ in range(POOL)], count


# --- Bauart B: Zustandsgraph mit Sprüngen und Rücksprüngen --------------------------------------------------------------------------------------

def structure_b(rng: SplitMix64) -> list:
    """Je Zustand die möglichen Folgezustände mit Gewichten: immer der nächste, manchmal ein Sprung nach vorn, manchmal ein Rücksprung."""
    n = _between(rng, 20, 40)
    successors = []
    for i in range(n - 1):
        targets, weights = [i + 1], [1.0]
        if rng.random() < 0.5 and i + 2 < n:
            targets.append(_between(rng, i + 2, min(n, i + 7) - 1))
            weights.append(_uniform(rng, 0.2, 2.0))
        if rng.random() < 0.25 and i >= 1:
            targets.append(_between(rng, max(0, i - 4), i - 1))
            weights.append(_uniform(rng, 0.1, 0.8))
        successors.append((targets, weights))
    return successors


def walk_b(successors: list, rng: SplitMix64, limit: int = 200) -> set:
    """Ein Irrlauf vom ersten bis zum letzten Zustand (höchstens `limit` Schritte)."""
    end = len(successors)
    place, visited = 0, {0}
    for _ in range(limit):
        if place == end:
            break
        targets, weights = successors[place]
        u = rng.random() * sum(weights)
        acc = 0.0
        for target, weight in zip(targets, weights):
            acc += weight
            if u < acc:
                break
        place = target
        visited.add(place)
    return visited


def tests_b(rng: SplitMix64) -> tuple[list, int]:
    successors = structure_b(rng)
    return [walk_b(successors, rng) for _ in range(POOL)], len(successors) + 1


# --- Bauart C: Funktionen mit gemeinsamen Hilfsfunktionen ----------------------------------------------------------------------------------------

def structure_c(rng: SplitMix64) -> tuple[list, list, int, int]:
    """Funktionen mit festen und bedingten Blöcken; jede kann spätere Funktionen aufrufen. Rückgabe (Blöcke, Aufrufe, öffentliche Funktionen, Zahl der Stellen)."""
    functions = _between(rng, 8, 12)
    public = _between(rng, 4, 6)
    blocks, calls, count = [], [], 0
    for i in range(functions):
        own = [(count, 1.0)]
        count += 1
        for _ in range(_between(rng, 0, 3)):
            own.append((count, _uniform(rng, 0.1, 0.9)))
            count += 1
        blocks.append(own)
        later = range(max(i + 1, public - 1), functions)
        number = min(len(later), _between(rng, 0, 2))
        calls.append([(j, _uniform(rng, 0.2, 0.9)) for j in sample(rng, later, number)])
    return blocks, calls, public, count


def run_c(blocks: list, calls: list, public: int, rng: SplitMix64) -> set:
    """Ein Test ruft 1 bis 3 öffentliche Funktionen auf (höchstens 100 Funktionsaufrufe insgesamt)."""
    stack = sample(rng, range(public), _between(rng, 1, 3))
    visited, depth = set(), 0
    while stack and depth < 100:
        i = stack.pop()
        depth += 1
        for block, p in blocks[i]:
            if rng.random() < p:
                visited.add(block)
        for j, p in calls[i]:
            if rng.random() < p:
                stack.append(j)
    return visited


def tests_c(rng: SplitMix64) -> tuple[list, int]:
    blocks, calls, public, count = structure_c(rng)
    return [run_c(blocks, calls, public, rng) for _ in range(POOL)], count


_TESTS = {"A": tests_a, "B": tests_b, "C": tests_c}


# --- Klassen -------------------------------------------------------------------------------------------------------------------------------------

def pool_matrix(tests: list, count: int) -> np.ndarray:
    """Matrix Test x Stelle aus den ausgeführten Stellen je Test."""
    matrix = np.zeros((len(tests), count), dtype=bool)
    for i, visited in enumerate(tests):
        matrix[i, list(visited)] = True
    return matrix


def merge_classes(matrix: np.ndarray) -> tuple[np.ndarray, tuple[tuple[int, ...], ...]]:
    """Stellen, die kein Test ausführt, entfallen; Stellen mit gleicher Spalte werden eine Klasse. Klassen in der Reihenfolge ihrer kleinsten Stelle."""
    groups: dict[bytes, list[int]] = {}
    for column in range(matrix.shape[1]):
        if matrix[:, column].any():
            groups.setdefault(matrix[:, column].tobytes(), []).append(column)
    members = tuple(tuple(group) for group in groups.values())
    return matrix[:, [group[0] for group in members]], members


@dataclass(frozen=True)
class Program:
    art: str
    seed: int
    matrix: np.ndarray                         # bool, 300 Tests x Klassen
    members: tuple[tuple[int, ...], ...]       # je Klasse die Codestellen (ab 0)
    attempts: int                              # so viele Programme wurden gezogen, bis eines 12 bis 40 Klassen hatte

    @property
    def classes(self) -> int:
        return self.matrix.shape[1]


def program_stream(art: str, seed: int) -> SplitMix64:
    """Eigener Zufallsstrom je Bauart und Programm-Seed."""
    return SplitMix64(_ART_OFFSET[art] * 1_000_000_000_000 + seed)


def make_program(art: str, seed: int) -> Program:
    """Programm der Bauart `art` samt Vorrat; Programme mit weniger als 12 oder mehr als 40 Klassen werden verworfen (derselbe Zufallsstrom zieht weiter)."""
    rng = program_stream(art, seed)
    attempts = 0
    while True:
        attempts += 1
        tests, count = _TESTS[art](rng)
        matrix, members = merge_classes(pool_matrix(tests, count))
        if MIN_CLASSES <= matrix.shape[1] <= MAX_CLASSES:
            matrix.setflags(write=False)
            return Program(art, seed, matrix, members, attempts)
