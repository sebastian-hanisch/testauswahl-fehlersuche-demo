"""Auswertung für die App: ein Programm samt Auswahlen, ein Lauf mit Ausgängen, die Vergleiche der Experimente, die eingefrorenen Tabellen und die Verdikte.

Die Verdikte sind reine Funktionen ((Art, Text); die App ruft st.<Art>(Text))."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

import tfs_constants as C
import tfs_faults as FA
import tfs_localize as L
import tfs_measure as ME
import tfs_programs as PR
import tfs_select as S
import tfs_solver as SO
from tfs_rng import SplitMix64

TABLE_PATH = Path(__file__).resolve().parent / "tfs_tabellen.json"
SAME_RANK = 0.05                       # Unterschiede unter so vielen Klassen gelten als „praktisch gleich viel Suche“
_ART_OFFSET = {"A": 1, "B": 2, "C": 3}


# --- Eingefrorene Tabellen -------------------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def load_table() -> dict:
    return json.loads(TABLE_PATH.read_text(encoding="utf-8"))


def records(art: str, role: str = "mess") -> list:
    return load_table()["programme"][art][role]


def advantage(art: str, q: float, measure: str, role: str = "mess") -> dict:
    """B1b: je Maß der auf den Abstimmprogrammen gewählte Gegner gegen die trennende Auswahl, auf Mess- oder frischen Programmen."""
    return ME.advantage(records(art, "abstimm"), records(art, role), q, measure)


def rule_mean(art: str, rule: str, q: float, measure: str, role: str = "mess") -> float:
    return ME.mean(ME.value_of(r, rule, q, measure) for r in records(art, role))


def rule_field(art: str, rule: str, field: str, role: str = "mess") -> float:
    return ME.mean(r["regeln"][rule][field] for r in records(art, role))


def class_range(art: str, role: str = "mess") -> tuple[int, int, float]:
    values = [r["klassen"] for r in records(art, role)]
    return min(values), max(values), ME.mean(values)


def proven_counts(art: str, role: str = "mess") -> tuple[int, int]:
    rows = records(art, role)
    return sum(r["bewiesen_kleinste"] for r in rows), sum(r["bewiesen_trennend"] for r in rows)


def best_cover_summary(art: str) -> dict:
    """B2: Gruppe und Maße der am besten trennenden Überdeckung gleicher Größe neben der Wahl des Lösers."""
    ties = load_table()["gleichstand"][art]
    return {"gruppe_loeser": rule_field(art, "kleinste", "gruppe"), "gruppe_beste": ME.mean(t["beste"]["gruppe"] for t in ties),
            "tests": rule_field(art, "kleinste", "tests"), "bewiesen": sum(t["bewiesen_beste"] for t in ties), "programme": len(ties),
            "werte_beste": {m: ME.mean(t["beste"]["werte"]["0.3"][i] for t in ties) for i, m in enumerate(L.MEASURES)}}


def separating_spread(art: str) -> dict:
    """B3: gleich kleine trennende Auswahlen aus 10 Spaltenreihenfolgen; je Programm schlechteste, mittlere und beste, dann gemittelt."""
    ties = load_table()["gleichstand"][art]
    rows = [t["permutationen"] for t in ties]
    opponent = advantage(art, 0.3, "alone")["gegner"]
    above = sum(min(row["alone03"]) > ME.value_of(r, opponent, 0.3, "alone") for row, r in zip(rows, records(art)))
    # Vorsprung in geprüften Klassen gegen den beim Rang gewählten Gegner, wenn man je Programm die erste, zweite, ... Auswahl nimmt und über die Programme mittelt
    rank_opponent = advantage(art, 0.3, "rank")["gegner"]
    gains = [ME.mean(ME.value_of(r, rank_opponent, 0.3, "rank") - row["rank03"][v] for row, r in zip(rows, records(art)))
             for v in range(min(len(row["rank03"]) for row in rows))]
    return {"vorsprung_min": min(gains), "vorsprung_max": max(gains), "vorsprung_faelle": len(gains),
            "alone_schlechteste": ME.mean(min(r["alone03"]) for r in rows), "alone_mittel": ME.mean(ME.mean(r["alone03"]) for r in rows),
            "alone_beste": ME.mean(max(r["alone03"]) for r in rows), "rank_beste": ME.mean(min(r["rank03"]) for r in rows),
            "rank_mittel": ME.mean(ME.mean(r["rank03"]) for r in rows), "rank_schlechteste": ME.mean(max(r["rank03"]) for r in rows),
            "schlechteste_ueber_gegner": above, "programme": len(rows), "anzahl_min": min(r["anzahl"] for r in rows),
            "verschieden_median": float(np.median([r["verschieden"] for r in rows])), "bewiesen": sum(r["bewiesen"] for r in rows),
            "gerechnet": sum(r["anzahl"] for r in rows), "gegner": opponent}


def alarm_summary(art: str, suite: str, rate: float) -> dict:
    """B5: je Formel Rang (Mittel über Programme) und Anteil allein auf Platz 1; dazu in wie vielen Programmen Naish2 den schlechteren Rang hat als Ochiai."""
    rows = load_table()["alarm"][art]
    key = f"{suite}|{float(rate)}"
    result = {f: (ME.mean(r["werte"][key][f][0] for r in rows), ME.mean(r["werte"][key][f][1] for r in rows)) for f in L.FORMULAS}
    result["naish_schlechter"] = sum(r["werte"][key]["naish2"][0] > r["werte"][key]["ochiai"][0] + 1e-9 for r in rows)
    result["programme"] = len(rows)
    return result


def chain_check() -> dict:
    rows = [r for art in PR.ARTS for r in load_table()["alarm"][art]]
    return {name: sum(r[name] for r in rows) for name in ("kette_verletzt", "kette_vergleiche", "rr_besser", "naish_besser", "faelle")}


def pair_summary(art: str, rule: str, q: float) -> dict:
    """B6: Maße für zwei Fehler, Mittel über Programme."""
    rows = load_table()["paare"][art]
    values = {m: ME.mean(r["regeln"][rule]["werte"][str(q)][i] for r in rows) for i, m in enumerate(FA.PAIR_MEASURES)}
    values["eindeutig"] = ME.mean(r["regeln"][rule]["eindeutig"] for r in rows)
    values["tests"] = ME.mean(r["regeln"][rule]["tests"] for r in rows)
    return values


def nested_share(art: str) -> float:
    return ME.mean(r["verschachtelt"] for r in load_table()["paare"][art])


# --- Ein Programm und seine Auswahlen -----------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Selections:
    cover: SO.Choice
    greedy: tuple[int, ...]
    diverse: tuple[int, ...]


def selections_for(program: PR.Program) -> Selections:
    """Die sofort rechenbaren Auswahlen. „Verschiedenste“ bekommt so viele Tests wie die gierig trennende (Variante 0 der Messung)."""
    cover = SO.smallest_cover(program.matrix, C.NODE_LIMIT_FAST)
    greedy = tuple(sorted(ME.greedy_suite(program, 0)))
    diverse = tuple(sorted(S.most_diverse(program.matrix, len(greedy), ME.rule_rng(program.art, program.seed, "verschiedenste", 0))))
    return Selections(cover, greedy, diverse)


def frozen_separating(art: str, seed: int):
    """Vorgerechnete kleinste trennende Auswahl der Programme aus den Beispielszenarien, sonst None."""
    entry = load_table().get("presets", {}).get(f"{art}{seed}")
    return None if entry is None else SO.Choice(tuple(entry["tests"]), SO.PROVEN if entry["bewiesen"] else SO.UNPROVEN, None)


# --- Ein Lauf ------------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class World:
    """Würfel eines Laufs: je Test des Vorrats ein Wurf für den ersten Fehler, den zweiten Fehler und den Fehlalarm. Derselbe Test geht so in jeder Auswahl
    gleich aus, und ein größeres q lässt nur gescheiterte Tests bestehen."""
    first: np.ndarray
    second: np.ndarray
    alarm: np.ndarray


def make_world(art: str, program_seed: int, outcome_seed: int) -> World:
    rng = SplitMix64(_ART_OFFSET[art] * 1_000_000_000_000 + 700_000_000_000 + program_seed * 10_000_000 + outcome_seed)
    block = FA.uniform_block(rng, 3 * PR.POOL).reshape(3, PR.POOL)
    return World(block[0], block[1], block[2])


def run_outcomes(matrix: np.ndarray, suite, fault: int, q: float, r: float, world: World) -> tuple[np.ndarray, np.ndarray]:
    """Ausgänge eines Fehlers in einem Lauf: (gescheitert je Test der Auswahl, davon Fehlalarm)."""
    tests = list(suite)
    executes = matrix[tests, fault]
    strikes = executes & (world.first[tests] >= q)
    false_alarm = ~executes & (world.alarm[tests] < r)
    return strikes | false_alarm, false_alarm


@dataclass(frozen=True)
class FaultView:
    failed: np.ndarray
    scores: dict                   # Formel -> Rangschlüssel je Klasse
    greater: int                   # Klassen echt über der Fehlerklasse (Ochiai)
    equal: int                     # Klassen mit demselben Wert, die Fehlerklasse mitgezählt
    any_failed: bool
    executed: bool                 # führt ein Test der Auswahl die Fehlerklasse aus?
    same_column: int               # andere Klassen mit derselben Spalte in der Auswahl
    rank: float                    # geprüfte Klassen bis zum Fehler (Mittel über die Reihenfolge der Gleichstände), dieser Lauf
    ranks: dict                    # je Formel derselbe Rang


def look(matrix: np.ndarray, suite, fault: int, failed: np.ndarray) -> FaultView:
    cov = matrix[list(suite)]
    ef, ep, f, p = L.counters(cov, failed)
    scores = {name: L.SCORE[name](ef, ep, f, p) for name in L.FORMULAS}
    any_failed = bool(failed.any())
    ranks = {}
    for name, values in scores.items():
        greater, equal = L.rank_counts(values, fault)
        ranks[name] = float(L.measures_from_counts(greater, equal, any_failed, cov.shape[1])["rank"])
    greater, equal = L.rank_counts(scores["ochiai"], fault)
    same = sum(1 for c in range(cov.shape[1]) if c != fault and np.array_equal(cov[:, c], cov[:, fault]))
    return FaultView(np.asarray(failed), scores, int(greater), int(equal), any_failed, bool(cov[:, fault].any()), same, ranks["ochiai"], ranks)


# --- Experiment 2 --------------------------------------------------------------------------------------------------------------------------------

def opponent_suites_live(program: PR.Program, name: str, size: int, cover) -> list[list[int]]:
    return ME.opponent_suites(program, name, size, cover)


def compare(program: PR.Program, separating, opponent_suites, q: float) -> tuple[dict, dict, bool]:
    """Exakte Maße der trennenden Auswahl und des Gegners (Mittel seiner Auswahlen) auf diesem Programm; dazu, ob der Gegner alle Klassen trennt."""
    sep = L.exact_measures(program.matrix, separating, (q,))[q]
    opp = L.mean_measures(program.matrix, opponent_suites, (q,))[q]
    all_separate = all(S.separates(program.matrix, s) for s in opponent_suites)
    return sep, opp, all_separate


# --- Experiment 3 --------------------------------------------------------------------------------------------------------------------------------

def cover_variants(program: PR.Program, count: int = 10) -> list[tuple[int, ...]]:
    """Gleich kleine Überdeckungen aus `count` Spaltenreihenfolgen (der Löser nimmt dann andere Wege zu gleich kleinen Lösungen)."""
    base = SO.smallest_cover(program.matrix, C.NODE_LIMIT_FAST)
    found = []
    for v in range(count):
        rng = ME.rule_rng(program.art, program.seed, "permutation", v, 1)
        order = list(range(PR.POOL))
        rng.shuffle(order)
        choice = SO.smallest_cover(program.matrix, C.NODE_LIMIT_FAST, order)
        if choice.tests is not None and len(choice.tests) == len(base.tests):
            found.append(choice.tests)
    return found


def cover_stats(program: PR.Program, suite) -> dict:
    values = L.exact_measures(program.matrix, suite, (0.3,))[0.3]
    return {"gruppe": L.mean_group_size(program.matrix, suite), "offen": S.unseparated_pairs(program.matrix, suite), **values}


# --- Experiment 4 --------------------------------------------------------------------------------------------------------------------------------

def e4_suite(program: PR.Program, name: str, greedy) -> list[int]:
    if name == "vorrat":
        return list(range(PR.POOL))
    if name == "zufall40":
        return S.random_suite(program.matrix, ME.RANDOM_SUITE, ME.rule_rng(program.art, program.seed, "zufall40"))
    return list(greedy)


def program_formula_ranks(program: PR.Program, suite, q: float, r: float, draws: int = C.E4_DRAWS) -> dict:
    """Je Formel der Rang im Mittel über alle Klassen als Fehlerstelle, `draws` gezogene Ausgänge je Klasse (alle Formeln sehen dieselben)."""
    cov = program.matrix[list(suite)]
    totals = {f: 0.0 for f in L.FORMULAS}
    for fault in range(program.classes):
        rng = ME.rule_rng(program.art, program.seed, "alarm", 90, fault)
        values = FA.sampled_formula_ranks(cov, fault, q, r, draws, rng, L.FORMULAS)
        for formula in L.FORMULAS:
            totals[formula] += float(values[formula]["rank"].mean())
    return {f: totals[f] / program.classes for f in L.FORMULAS}


# --- Experiment 5 --------------------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class PairView:
    failed: np.ndarray                      # Ausgänge bei sicher scheiternden Tests
    others: tuple[tuple[int, ...], ...]     # andere Fehlermengen mit 1 oder 2 Klassen mit demselben Muster
    nested_child: int | None                # Klasse, die in der anderen verschachtelt ist (im ganzen Vorrat)
    nested_parent: int | None


def pair_view(matrix: np.ndarray, suite, a: int, b: int) -> PairView:
    cov = matrix[list(suite)]
    child = parent = None
    if FA.nested(matrix, a, b):
        child, parent = a, b
    elif FA.nested(matrix, b, a):
        child, parent = b, a
    return PairView(FA.failing_pattern(cov, (a, b)), tuple(FA.same_pattern(cov, (a, b))), child, parent)


# --- Zahlen als Text ------------------------------------------------------------------------------------------------------------------------------

def fmt(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def pct(share: float, digits: int = 1) -> str:
    return f"{fmt(100 * share, digits)} %"


def klass(index: int) -> str:
    return f"K{index + 1}"


def klassen_wort(count: int) -> str:
    return "1 Klasse" if count == 1 else f"{count} Klassen"


# --- Verdikte -----------------------------------------------------------------------------------------------------------------------------------

def verdict_single(view: FaultView, classes: int) -> tuple[str, str]:
    """Experiment 1: wo steht die Fehlerklasse in diesem Lauf (Ochiai)? Jeder Text nennt, wie viele Klassen man bis zum Fehler prüft."""
    search = f"Bis zum Fehler sind im Mittel **{fmt(view.rank, 1)} Klassen** zu prüfen (von {classes}; Gleichstände in zufälliger Reihenfolge)."
    if not view.executed:
        return "warning", "Kein Test dieser Auswahl führt die Fehlerklasse aus: Ochiai kann sie dann nicht nach vorn bringen. " + search
    if not view.any_failed:
        return "info", "Kein Test ist gescheitert: Ochiai stellt dann alle Klassen gleich. " + search
    if view.greater == 0 and view.equal == 1:
        return "success", "Der Fehler steht **allein auf Platz 1**. Bis zum Fehler ist genau **1 Klasse** zu prüfen."
    if view.greater == 0:
        shared = view.equal - 1
        text = f"Er **teilt Platz 1** mit {klassen_wort(shared)}. "
        if view.same_column:
            text += f"Davon haben {view.same_column} dieselbe Spalte: **Kein Ausgang dieser Tests kann sie trennen.** "
        if view.same_column < shared:
            text += ("Die übrigen sind bei diesem Ausgang gleichauf; ein anderer Ausgang kann sie trennen. " if view.same_column
                     else "Keine davon hat dieselbe Spalte: Gleichauf sind sie bei diesem Ausgang, ein anderer kann sie trennen. ")
        return "warning", text + search
    tie = f", gleichauf mit {klassen_wort(view.equal - 1)}" if view.equal > 1 else ""
    return "warning", f"Er steht nur **auf Platz {view.greater + 1}**{tie}. " + search


def verdict_compare(sep: dict, opp: dict, opponent_name: str, tests: int, q: float, opponent_separates_all: bool) -> tuple[str, str]:
    """Experiment 2: trennende Auswahl gegen gleich viele anders gewählte Tests auf diesem Programm. Beide Zählweisen stehen immer zusammen."""
    base = (f"Bis zum Fehler: trennend **{fmt(sep['rank'])}**, {opponent_name} **{fmt(opp['rank'])}** Klassen im Mittel (dieses Programm, {tests} Tests, "
            f"alle Klassen als Fehlerstelle). Allein auf Platz 1: {pct(sep['alone'])} gegen {pct(opp['alone'])}; Trefferchance {pct(sep['hit'])} gegen "
            f"{pct(opp['hit'])}.")
    if q == 0:
        base += " Bei q = 0 steht der Fehler mit der trennenden Auswahl per Konstruktion allein auf Platz 1 (1 Klasse zu prüfen)."
        if opponent_separates_all:
            return "info", base + " Auf diesem Programm trennt auch die Gegner-Auswahl alle Klassen: Bei q = 0 gibt es keinen Unterschied."
    gap = 100 * (sep["alone"] - opp["alone"])
    if abs(sep["rank"] - opp["rank"]) < SAME_RANK:
        return "info", base + (f" Hier ist es **praktisch gleich viel Suche** (Abstand unter {fmt(SAME_RANK)} Klassen), auch wenn „allein auf Platz 1“ "
                               f"{fmt(abs(gap), 0)} Punkte auseinanderliegt.")
    if sep["rank"] > opp["rank"]:
        return "warning", base + " Hier muss man mit der **trennenden Auswahl mehr prüfen** als mit dem Gegner."
    return "success", base + f" Hier muss man mit der trennenden Auswahl **{fmt(opp['rank'] - sep['rank'])} Klassen weniger** prüfen."


def verdict_covers(tests: int, groups: list, best_proven: bool | None) -> tuple[str, str]:
    """Experiment 3: Gruppengröße unter den geprüften gleich kleinen Überdeckungen. `groups` enthält zuerst die Wahl des Lösers.
    `best_proven` ist None, solange die am besten trennende nicht gerechnet wurde."""
    solver, low, high = groups[0], min(groups), max(groups)
    if high - low < 1e-9:
        text = f"Alle geprüften gleich kleinen Auswahlen haben hier dieselbe Gruppengröße: {fmt(solver)} Klassen ({tests} Tests)."
        kind = "info"
    else:
        text = f"Gleich viele Tests ({tests}), aber Gruppe **{fmt(low)} statt {fmt(high)}** Klassen unter den geprüften; die Wahl des Lösers: {fmt(solver)}."
        kind = "warning"
    if best_proven is None:
        text += " Die am besten trennende Überdeckung ist noch nicht gerechnet."
    elif not best_proven:
        text += " Die am besten trennende ist im Knotenbudget nicht bewiesen."
    return kind, text


def verdict_formula(rate: float, view: FaultView, had_false_alarm: bool) -> tuple[str, str]:
    """Experiment 4: der bewiesene Rangsatz ohne Fehlalarme; mit Fehlalarmen der Rang dieses Laufs."""
    if rate == 0:
        text = ("**Das ist bewiesen:** Beim Rang der Fehlerstelle liegt Naish2 nie hinter Ochiai, Ochiai nie hinter Jaccard, Jaccard nie hinter Tarantula, "
                "unter diesen drei Voraussetzungen: genau ein Fehler; nur Tests, die ihn ausführen, scheitern; mindestens ein Test scheitert.")
        if not view.any_failed:
            text += " In diesem Lauf scheitert kein Test; dann zählt die Demo alle Klassen als gleichauf."
        return "success", text
    a, b = view.ranks["naish2"], view.ranks["ochiai"]
    intro = "Ein Test kann nun ohne Fehler scheitern: **Der Satz gilt nicht mehr.** "
    if not had_false_alarm:
        intro += "In diesem Lauf ist kein Fehlalarm aufgetreten. "
    if abs(a - b) < 1e-9:
        return "info", intro + f"In diesem Lauf prüft man mit Naish2 und mit Ochiai im Mittel gleich viele Klassen bis zum Fehler ({fmt(a, 1)}): Beide gleich."
    kind = "warning" if a > b else "info"
    return kind, intro + f"In diesem Lauf steht die Fehlerstelle mit Naish2 auf Platz **{fmt(a, 1)}**, mit Ochiai auf Platz **{fmt(b, 1)}** (Gleichstände gemittelt)."


def verdict_two(view: PairView, a: int, b: int) -> tuple[str, str]:
    """Experiment 5 (sicher scheiternde Tests): verschachtelt; Muster eines Einzelfehlers; mehrere Fehlermengen mit demselben Muster; eindeutig."""
    if view.nested_child is not None:
        c, p = klass(view.nested_child), klass(view.nested_parent)
        return "warning", (f"**Verschachtelt:** Jeder Test des Vorrats, der {c} ausführt, führt auch {p} aus. Bei sicher scheiternden Tests sehen die Fehler in {c} und "
                         f"{p} in jeder Testauswahl aus wie {p} allein: **Keine Testauswahl kann diese zwei von diesem einen unterscheiden.**")
    if not view.failed.any():
        return "info", "Kein Test scheitert: Diese Auswahl führt keine der beiden Klassen aus."
    singles = [s[0] for s in view.others if len(s) == 1]
    if singles:
        more = f" (und {len(singles) - 1} weitere mit gleicher Spalte)" if len(singles) > 1 else ""
        return "warning", f"**Dieses Muster erzeugt auch der Einzelfehler {klass(singles[0])}**{more}: Die Rangliste zeigt auf ihn."
    if len(view.others) == 1:
        return "warning", "Dasselbe Muster hat 1 andere Fehlermenge mit zwei Klassen."
    if view.others:
        return "warning", f"Dasselbe Muster haben {len(view.others)} andere Fehlermengen mit zwei Klassen."
    return "success", f"Das Muster von {klass(a)} und {klass(b)} ist hier unter allen Fehlermengen mit einer oder zwei Klassen eindeutig."


# --- Suche der Beispielszenarien und Zeitmessung -----------------------------------------------------------------------------------------------------

def search_scenarios(say) -> dict:
    """Sucht zu jedem Merkmal den kleinsten Programm-Seed (und darin die kleinste Klasse bzw. den kleinsten Ausgang). Die Szenarien sind danach ausgewählt."""
    found = {}

    program = PR.make_program("A", 0)
    greedy = selections_for(program).greedy
    for fault in range(program.classes):
        world = make_world("A", 0, 0)
        view = look(program.matrix, greedy, fault, run_outcomes(program.matrix, greedy, fault, 0.3, 0.0, world)[0])
        if view.any_failed and view.greater == 0 and view.equal == 1:
            found["start"] = {"art": "A", "program": 0, "fault": fault + 1, "oseed": 0}
            break
    say(f"start: {found.get('start')}")

    for seed in range(200):
        program = PR.make_program("B", seed)
        cover = SO.smallest_cover(program.matrix, C.NODE_LIMIT_FAST).tests
        groups = L.column_groups(program.matrix[list(cover)])
        biggest = max(groups, key=len)
        if len(biggest) >= 8:
            fault = min(biggest)
            view = look(program.matrix, cover, fault, program.matrix[list(cover), fault])
            found["abgedeckt"] = {"art": "B", "program": seed, "fault": fault + 1, "oseed": 0, "gruppe": len(biggest), "equal": view.equal}
            break
    say(f"abgedeckt: {found.get('abgedeckt')}")

    for seed in range(500):
        program = PR.make_program("C", seed)
        sel = selections_for(program)
        suites = ME.opponent_suites(program, "verschiedenste", len(sel.greedy), sel.cover.tests)
        sep, opp, _ = compare(program, sel.greedy, suites, 0.3)
        if abs(sep["rank"] - opp["rank"]) < SAME_RANK and sep["alone"] - opp["alone"] >= 0.20:
            found["gleich"] = {"art": "C", "program": seed, "sep": sep, "opp": opp}
            break
    say(f"gleich viele: {found.get('gleich')}")

    done = False
    for seed in range(50):
        program = PR.make_program("A", seed)
        pool = list(range(PR.POOL))
        for fault in range(program.classes):
            for oseed in range(5):
                failed, alarms = run_outcomes(program.matrix, pool, fault, 0.3, 0.02, make_world("A", seed, oseed))
                view = look(program.matrix, pool, fault, failed)
                if alarms.any() and view.ranks["ochiai"] == 1 and view.ranks["naish2"] > 1:
                    found["alarm"] = {"art": "A", "program": seed, "fault": fault + 1, "oseed": oseed, "naish": view.ranks["naish2"]}
                    done = True
                    break
            if done:
                break
        if done:
            break
    say(f"fehlalarm: {found.get('alarm')}")

    for seed in range(100):
        program = PR.make_program("A", seed)
        greedy = selections_for(program).greedy
        hit = None
        for a in range(program.classes):
            for b in range(program.classes):
                if a == b:
                    continue
                view = pair_view(program.matrix, greedy, a, b)
                singles = [s[0] for s in view.others if len(s) == 1]
                if view.nested_child is None and singles and a not in singles and b not in singles:
                    hit = {"art": "A", "program": seed, "fault": a + 1, "fault2": b + 1, "einzel": singles[0] + 1}
                    break
            if hit:
                break
        if hit:
            found["zwei"] = hit
            break
    say(f"zwei wie einer: {found.get('zwei')}")

    program = PR.make_program("A", 0)
    for child in range(program.classes):
        # nur Eltern, die nicht ohnehin jeder Test ausführt
        parents = [c for c in FA.nested_parent(program.matrix, child) if not program.matrix[:, c].all()]
        if parents:
            found["verschachtelt"] = {"art": "A", "program": 0, "fault": child + 1, "fault2": parents[0] + 1}
            break
    say(f"verschachtelt: {found.get('verschachtelt')}")
    return found


def timing_report(say, programs: int = 20) -> None:
    """Rechenzeiten der Live-Rechnungen, je Bauart `programs` Programme."""
    import time

    for art in PR.ARTS:
        rows = {name: [] for name in ("Programm", "sofortige Auswahlen", "E2 (Gegner live, exakt)", "E3 (10 Reihenfolgen)", "E4 (ganzer Vorrat, Mittel)",
                                      "E5", "kleinste trennende (Knopf, 1000 Knoten)", "beste Überdeckung (Knopf, 1000 Knoten)")}
        proven = {"trennend": 0, "beste": 0}
        for seed in range(programs):
            def clock(name, call):
                start = time.perf_counter()
                value = call()
                rows[name].append(time.perf_counter() - start)
                return value

            program = clock("Programm", lambda: PR.make_program(art, seed))
            sel = clock("sofortige Auswahlen", lambda: selections_for(program))
            clock("E2 (Gegner live, exakt)", lambda: [compare(program, sel.greedy, ME.opponent_suites(program, name, len(sel.greedy), sel.cover.tests), 0.3)
                                                     for name in C.LIVE_OPPONENTS[:1]])
            clock("E3 (10 Reihenfolgen)", lambda: [cover_stats(program, s) for s in cover_variants(program)])
            clock("E4 (ganzer Vorrat, Mittel)", lambda: program_formula_ranks(program, list(range(PR.POOL)), 0.3, 0.02))
            clock("E5", lambda: pair_view(program.matrix, list(range(PR.POOL)), 0, 1))
            sep = clock("kleinste trennende (Knopf, 1000 Knoten)", lambda: SO.smallest_separating(program.matrix, C.NODE_LIMIT_APP))
            best = clock("beste Überdeckung (Knopf, 1000 Knoten)", lambda: SO.best_separating_cover(program.matrix, len(sel.cover.tests), C.NODE_LIMIT_BEST_COVER_APP))
            proven["trennend"] += sep.proven
            proven["beste"] += best.proven
        say(f"== Bauart {art} ({programs} Programme)")
        for name, values in rows.items():
            say(f"   {name:42s} Median {np.median(values):6.2f} s, größter {max(values):6.2f} s")
        say(f"   bewiesen: kleinste trennende {proven['trennend']}/{programs}, beste Überdeckung {proven['beste']}/{programs}")
