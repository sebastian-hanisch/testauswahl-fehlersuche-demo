"""Die Messungen je Programm: Auswahlregeln gleicher Größe, die vier Maße, Gleichstände unter gleich kleinen Auswahlen, Fehlalarme und zwei Fehler.

Zähleinheit ist ein Programm; je Programm ist jede Klasse einmal die Fehlerstelle, und die Maße werden über alle Klassen gemittelt. Wo Auswahlregeln
Gleichstände durch Würfeln entscheiden, wird über VARIANTS Auswahlen gemittelt. Bei Auswahlen aus höchstens etwa zehn Tests sind die Maße exakt über alle
Ausgangsmuster gerechnet."""



import tfs_faults as FA
import tfs_localize as L
import tfs_programs as PR
import tfs_select as S
import tfs_solver as SO
from tfs_rng import SplitMix64

VARIANTS = 10
QS = (0.0, 0.1, 0.3, 0.5)
ALARM_RATES = (0.0, 0.02, 0.10)
ALARM_Q = 0.3
ALARM_DRAWS = 200
RANDOM_SUITE = 40
PAIR_LIMIT = 60
PAIR_QS = (0.0, 0.3)
PAIR_DRAWS = 100
NODE_LIMIT = 20_000                  # Knotenbudget der Messung
NODE_LIMIT_BEST_COVER = 20_000

TUNING = tuple(range(100, 130))      # hier wird je Maß der Gegner gewählt
MEASURED = tuple(range(0, 30))       # hier wird gemessen
FRESH = tuple(range(200, 230))       # frische Programme derselben Bauart

OPPONENTS = ("zufall", "seltenste", "zusaetzlich", "verschiedenste", "zweifach")
RULE_NAMES = {
    "zufall": "kleinste Überdeckung + Zufallstests", "seltenste": "kleinste Überdeckung + seltenste mehrfach", "zusaetzlich": "zusätzliche Abdeckung mit Neustart",
    "verschiedenste": "verschiedenste Tests", "zweifach": "zweifach abdecken (exakt)", "trennend": "kleinste trennende Auswahl", "gierig": "gierig trennend (eigene Größe)",
    "kleinste": "kleinste Überdeckung (Wahl des Lösers)", "kleinste_beste": "kleinste Überdeckung, am besten trennend",
    "zufall40": "40 Zufallstests", "vorrat": "ganzer Vorrat (300 Tests)",
}
_RULE_IDS = {"zufall": 1, "seltenste": 2, "zusaetzlich": 3, "verschiedenste": 4, "gierig": 5, "permutation": 6, "zufall40": 7, "paare": 8, "alarm": 9, "paarziehung": 10}
_ART_OFFSET = {"A": 1, "B": 2, "C": 3}


def rule_rng(art: str, seed: int, rule: str, variant: int = 0, extra: int = 0) -> SplitMix64:
    """Eigener Zufallsstrom je Bauart, Programm, Regel und Variante (getrennt von den Strömen der Programme)."""
    return SplitMix64(_ART_OFFSET[art] * 1_000_000_000_000 + 100_000_000_000 + seed * 1_000_000 + _RULE_IDS[rule] * 10_000 + variant * 100 + extra)


def opponent_suites(program: PR.Program, name: str, size: int, base_cover) -> list[list[int]]:
    """Die VARIANTS Auswahlen eines Gegners mit `size` Tests (bei „zweifach“ eine einzige, vom Löser gewählt und mit Zufallstests aufgefüllt)."""
    m, art, seed = program.matrix, program.art, program.seed
    if name == "zweifach":
        choice = SO.most_double_covered(m, size, NODE_LIMIT)
        return [S.fill_random(m, choice.tests, size, rule_rng(art, seed, "zufall", 99))]
    suites = []
    for v in range(VARIANTS):
        rng = rule_rng(art, seed, name, v)
        if name == "zufall":
            suites.append(S.fill_random(m, base_cover, size, rng))
        elif name == "seltenste":
            suites.append(S.fill_rarest(m, base_cover, size, rng))
        elif name == "zusaetzlich":
            suites.append(S.additional_coverage(m, size, rng))
        elif name == "verschiedenste":
            suites.append(S.most_diverse(m, size, rng))
        else:
            raise ValueError(name)
    return suites


def greedy_suite(program: PR.Program, variant: int = 0) -> list[int]:
    return S.greedy_separating(program.matrix, rule_rng(program.art, program.seed, "gierig", variant))


def _measure_rule(matrix, suites) -> dict:
    values = L.mean_measures(matrix, suites, QS)
    return {"tests": sum(len(s) for s in suites) / len(suites),
            "gruppe": sum(L.mean_group_size(matrix, s) for s in suites) / len(suites),
            "abgedeckt": sum(float(matrix[list(s)].any(axis=0).mean()) for s in suites) / len(suites),
            "werte": {str(q): [values[q][name] for name in L.MEASURES] for q in QS},
            "auswahlen": [sorted(int(t) for t in s) for s in suites]}


def selections(program: PR.Program) -> dict:
    """Kleinste Überdeckung, kleinste trennende Auswahl und die Gegner gleicher Größe wie die trennende."""
    m = program.matrix
    cover = SO.smallest_cover(m, NODE_LIMIT)
    separating = SO.smallest_separating(m, NODE_LIMIT)
    size = len(separating.tests)
    suites = {"trennend": [list(separating.tests)], "kleinste": [list(cover.tests)],
              "gierig": [greedy_suite(program, v) for v in range(VARIANTS)]}
    for name in OPPONENTS:
        suites[name] = opponent_suites(program, name, size, cover.tests)
    return {"cover": cover, "separating": separating, "suites": suites}


def measure_basic(art: str, seed: int) -> dict:
    """B1 und B1b für ein Programm."""
    program = PR.make_program(art, seed)
    chosen = selections(program)
    record = {"art": art, "seed": seed, "klassen": program.classes, "bewiesen_kleinste": chosen["cover"].proven,
              "bewiesen_trennend": chosen["separating"].proven, "regeln": {}}
    for name, suites in chosen["suites"].items():
        record["regeln"][name] = _measure_rule(program.matrix, suites)
    return record


def measure_ties(art: str, seed: int) -> dict:
    """B2 (am besten trennende gleich kleine Überdeckung) und B3 (gleich kleine trennende Auswahlen aus VARIANTS Spaltenreihenfolgen)."""
    program = PR.make_program(art, seed)
    m = program.matrix
    cover = SO.smallest_cover(m, NODE_LIMIT)
    best = SO.best_separating_cover(m, len(cover.tests), NODE_LIMIT_BEST_COVER)
    record = {"art": art, "seed": seed, "bewiesen_beste": best.proven, "beste": _measure_rule(m, [list(best.tests)])}
    separating = SO.smallest_separating(m, NODE_LIMIT)
    size = len(separating.tests)
    others, proven = [], 0
    for v in range(VARIANTS):
        rng = rule_rng(art, seed, "permutation", v)
        order = list(range(PR.POOL))
        rng.shuffle(order)
        choice = SO.smallest_separating(m, NODE_LIMIT, order)
        if choice.tests is not None and len(choice.tests) == size:
            others.append(list(choice.tests))
            proven += choice.proven
    record["permutationen"] = {"anzahl": len(others), "bewiesen": proven, "verschieden": len({tuple(s) for s in others}),
                               "auswahlen": others,
                               "alone03": [L.exact_measures(m, s, (0.3,))[0.3]["alone"] for s in others],
                               "rank03": [L.exact_measures(m, s, (0.3,))[0.3]["rank"] for s in others]}
    return record


def measure_alarms(art: str, seed: int, suites: dict) -> dict:
    """B5 und der Rangsatz: Formeln bei Fehlalarmen, auf der trennenden Auswahl, 40 Zufallstests und dem ganzen Vorrat; q = 0,3."""
    program = PR.make_program(art, seed)
    m = program.matrix
    chosen = {"trennend": suites["trennend"][0], "zufall40": S.random_suite(m, RANDOM_SUITE, rule_rng(art, seed, "zufall40")), "vorrat": list(range(PR.POOL))}
    record = {"art": art, "seed": seed, "werte": {}, "kette_verletzt": 0, "kette_vergleiche": 0, "rr_besser": 0, "naish_besser": 0, "faelle": 0}
    for number, (name, suite) in enumerate(chosen.items()):
        cov = m[list(suite)]
        for i, r in enumerate(ALARM_RATES):
            totals = {f: [0.0, 0.0] for f in L.FORMULAS}
            for fault in range(program.classes):
                rng = rule_rng(art, seed, "alarm", number * 10 + i, fault)
                values = FA.sampled_formula_ranks(cov, fault, ALARM_Q, r, ALARM_DRAWS, rng, L.FORMULAS)
                for formula in L.FORMULAS:
                    totals[formula][0] += float(values[formula]["rank"].mean())
                    totals[formula][1] += float(values[formula]["alone"].mean())
                if r == 0:
                    for first, second in zip(L.CHAIN, L.CHAIN[1:]):
                        record["kette_verletzt"] += int((values[first]["rank"] > values[second]["rank"]).sum())
                        record["kette_vergleiche"] += ALARM_DRAWS
                    record["rr_besser"] += int((values["russelrao"]["rank"] < values["naish2"]["rank"]).sum())
                    record["naish_besser"] += int((values["naish2"]["rank"] < values["russelrao"]["rank"]).sum())
                    record["faelle"] += ALARM_DRAWS
            record["werte"][f"{name}|{r}"] = {f: [totals[f][0] / program.classes, totals[f][1] / program.classes] for f in L.FORMULAS}
    return record


def sample_pairs(classes: int, rng: SplitMix64, limit: int = PAIR_LIMIT) -> list[tuple[int, int]]:
    """Bis zu `limit` verschiedene Klassenpaare."""
    pairs = [(a, b) for a in range(classes) for b in range(a + 1, classes)]
    if len(pairs) <= limit:
        return pairs
    return sorted(PR.sample(rng, pairs, limit))


PAIR_RULES = ("kleinste", "zusaetzlich", "seltenste", "verschiedenste", "trennend", "vorrat")


def measure_pairs(art: str, seed: int, suites: dict) -> dict:
    """B6: zwei Fehler zugleich."""
    program = PR.make_program(art, seed)
    m = program.matrix
    pairs = sample_pairs(program.classes, rule_rng(art, seed, "paare"))
    verschachtelt = sum(FA.nested(m, a, b) or FA.nested(m, b, a) for a, b in pairs) / len(pairs)
    record = {"art": art, "seed": seed, "paare": len(pairs), "verschachtelt": verschachtelt, "regeln": {}}
    for number, name in enumerate(PAIR_RULES):
        chosen = [list(range(PR.POOL))] if name == "vorrat" else suites[name]
        totals = {str(q): {x: 0.0 for x in FA.PAIR_MEASURES} for q in PAIR_QS}
        unique = 0.0
        for v, suite in enumerate(chosen):
            cov = m[list(suite)]
            for index, (a, b) in enumerate(pairs):
                if name == "vorrat":
                    for j, q in enumerate(PAIR_QS):
                        values = FA.sampled_pair_measures(cov, a, b, q, PAIR_DRAWS, rule_rng(art, seed, "paarziehung", j, index))
                        for x in FA.PAIR_MEASURES:
                            totals[str(q)][x] += values[x]
                else:
                    exact = FA.exact_pair_measures(cov, a, b, PAIR_QS)
                    for q in PAIR_QS:
                        for x in FA.PAIR_MEASURES:
                            totals[str(q)][x] += exact[q][x]
            unique += FA.unique_pair_share(cov, pairs)
        scale = len(chosen) * len(pairs)
        record["regeln"][name] = {"tests": sum(len(s) for s in chosen) / len(chosen), "eindeutig": unique / len(chosen),
                                  "werte": {q: [totals[q][x] / scale for x in FA.PAIR_MEASURES] for q in totals}}
    return record


# --- Zusammenfassen -----------------------------------------------------------------------------------------------------------------------------

def mean(values) -> float:
    values = list(values)
    return sum(values) / len(values)


def _better(measure: str, a: float, b: float) -> float:
    """Vorsprung von a gegenüber b in der Richtung „besser“ (beim Rang ist kleiner besser)."""
    return b - a if measure == "rank" else a - b


def value_of(record: dict, rule: str, q: float, measure: str) -> float:
    return record["regeln"][rule]["werte"][str(q)][L.MEASURES.index(measure)]


def advantage(tuning: list, evaluated: list, q: float, measure: str, opponents=OPPONENTS, tolerance: float = 1e-12) -> dict:
    """Gegner je Maß auf den Abstimmprogrammen wählen und auf den Messprogrammen gegen die trennende Auswahl halten."""
    means = {name: mean(value_of(r, name, q, measure) for r in tuning) for name in opponents}
    chosen = min(means, key=means.get) if measure == "rank" else max(means, key=means.get)
    differences = [_better(measure, value_of(r, "trennend", q, measure), value_of(r, chosen, q, measure)) for r in evaluated]
    hindsight = [min(_better(measure, value_of(r, "trennend", q, measure), value_of(r, name, q, measure)) for name in opponents) for r in evaluated]
    return {"gegner": chosen, "trennend": mean(value_of(r, "trennend", q, measure) for r in evaluated),
            "gegner_wert": mean(value_of(r, chosen, q, measure) for r in evaluated), "vorsprung": mean(differences),
            "besser": sum(d > tolerance for d in differences), "schlechter": sum(d < -tolerance for d in differences), "programme": len(differences),
            "vorsprung_je_programm_bester": mean(hindsight), "besser_je_programm_bester": sum(d > tolerance for d in hindsight)}


