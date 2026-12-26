"""Texte und Tabellen der App. Jede Zahl über viele Programme wird aus den eingefrorenen Tabellen gebildet."""

import tfs_constants as C
import tfs_evaluation as ev
import tfs_faults as FA
import tfs_localize as L
import tfs_measure as ME
import tfs_programs as PR

SEPARATING_TIME = "bis etwa 15 s"

INTRO = """
Ein Testplan, der **jede Codestelle mindestens einmal** ausführt (abdecken heißt hier „mindestens einmal“, nicht „genau einmal“), sagt noch nicht, **welche** Stelle einen gescheiterten Test verursacht hat. Diese Demo vergleicht an erfundenen Programmen Testauswahlen danach, wie gut ihre Ergebnisse den Fehler eingrenzen. Der Leitsatz: **Eine Garantie (alles trennbar) ist noch keine Ersparnis (weniger suchen).**

Weiter unten: die Abschnitte **🔬 Experiment 2 bis 5**, **🚧 Wo die Annahmen enden**, **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""

HOW_IT_WORKS = """
1. **Vorrat:** Ein erfundenes Programm wird 300-mal ausgeführt. Ein **Test** ist die Menge der Codestellen, die er ausführt. Stellen, die im ganzen Vorrat von denselben Tests ausgeführt werden, bilden eine **Klasse**: Mit diesen Tests sind sie nie trennbar. Gezählt wird in Klassen.
2. **Auswahl:** Einige Tests werden **vorab** ausgewählt. Die **kleinste Überdeckung** führt jede Klasse mindestens einmal aus. Eine **trennende Auswahl** führt jede Klasse aus und hat zusätzlich für **jedes Klassenpaar** einen Test, der genau eine der beiden ausführt; das ist eine Mengenüberdeckung, deren Elemente auch die Paare sind (englisch test set problem, Testmengenproblem). Dafür braucht man mindestens so viele Tests, dass es für jede Klasse ein eigenes Muster ungleich null gibt.
3. **Fehler:** Genau eine Klasse ist fehlerhaft. Ein Test, der sie ausführt, scheitert, besteht aber mit Wahrscheinlichkeit q trotzdem.
4. **Verdacht:** Je Klasse zählt man gescheiterte und bestandene Tests, die sie ausführen, und ordnet die Klassen nach einer **Verdachtsformel** (englisch spectrum-based fault localization), hier zunächst Ochiai.
5. **Suche:** Man prüft die Klassen in dieser Reihenfolge, gleich verdächtige in zufälliger Reihenfolge. Gemessen wird, wie viele man bis zum Fehler prüft.
"""

METHOD_TABLE = """
| Auswahl oder Maß | Was es ist |
|---|---|
| **kleinste Überdeckung** | kleinste Testauswahl, die jede Klasse mindestens einmal ausführt (HiGHS); bei mehreren gleich kleinen nennt der Löser eine |
| **am besten trennende gleich kleine** | gleich viele Tests wie die kleinste Überdeckung, aber möglichst wenige Klassenpaare mit gleicher Spalte (auf Knopfdruck) |
| **gierig trennend** | nimmt immer den Test, der die meisten offenen Klassen und Klassenpaare erledigt; trennt alles, ist nicht bewiesen die kleinste |
| **kleinste trennende** | kleinste trennende Auswahl (HiGHS mit Knotenbudget, auf Knopfdruck; ohne Beweis heißt sie „beste gefundene“) |
| **verschiedenste Tests** | erst ein Test mit den meisten Klassen, dann immer der mit dem größten Mindestabstand zu den gewählten |
| **kleinste Überdeckung + seltenste mehrfach** | zur kleinsten Überdeckung immer der Test, der die meisten bisher am seltensten ausgeführten Klassen ausführt |
| **kleinste Überdeckung + Zufallstests**, **zusätzliche Abdeckung mit Neustart**, **zweifach abdecken (exakt)** | weitere Gegner (eingefroren): mit Zufallstests auffüllen; gierig die meisten noch offenen Klassen, nach voller Abdeckung von vorn; möglichst viele Klassen zweimal (HiGHS) |
| **Ochiai** | ef / √(F · (ef + ep)); ef, ep: gescheiterte und bestandene Tests, die die Klasse ausführen; F: alle gescheiterten |
| **Naish2, Jaccard, Tarantula, Russel-Rao** | weitere Verdachtsformeln, siehe Formeln unten |
| **geprüfte Klassen bis zum Fehler** | Rang der Fehlerklasse, Gleichstände gemittelt; scheitert kein Test, (K + 1) / 2. **Hauptmaß** |
| **Trefferchance** | Wahrscheinlichkeit, beim zufälligen Griff unter die höchsten Werte den Fehler zu treffen; scheitert kein Test, 1 / K |
| **allein auf Platz 1** | die Fehlerklasse hat als einzige den höchsten Wert; zählt jeden Gleichstand als Fehlschlag (daneben immer die geprüften Klassen lesen) |
"""


def thousands(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def _range(values, digits: int = 1) -> str:
    low, high = min(values), max(values)
    return f"{ev.fmt(low, digits)} bis {ev.fmt(high, digits)}"


SAME_OPPONENT = "verschiedenste"       # bei Trefferchance und „allein auf Platz 1“ in allen drei Bauarten der gewählte Gegner


def same_opponent_gains() -> dict:
    """Alle drei Maße gegen denselben Gegner „verschiedenste Tests“ (Programme 0 bis 29, q = 0,3): Vorsprung der trennenden Auswahl."""
    result = {"rank": [], "rank_gegner": [], "rank_anteil": [], "hit": [], "alone": []}
    for art in PR.ARTS:
        other = ev.rule_mean(art, SAME_OPPONENT, 0.3, "rank")
        gain = other - ev.rule_mean(art, "trennend", 0.3, "rank")
        result["rank"].append(gain)
        result["rank_gegner"].append(other)
        result["rank_anteil"].append(100 * gain / other)
        for measure in ("hit", "alone"):
            result[measure].append(100 * (ev.rule_mean(art, "trennend", 0.3, measure) - ev.rule_mean(art, SAME_OPPONENT, 0.3, measure)))
    return result


def alone_against_rank_opponents() -> list[float]:
    """„Allein auf Platz 1“ (Punkte) gegen die Gegner, die für die geprüften Klassen gewählt wurden."""
    return [100 * (ev.rule_mean(a, "trennend", 0.3, "alone") - ev.rule_mean(a, ev.advantage(a, 0.3, "rank")["gegner"], 0.3, "alone")) for a in PR.ARTS]


def core_numbers() -> dict:
    """Die Zahlen der Kernbotschaft: Bauarten A, B, C auf den Messprogrammen 0 bis 29, q = 0,3."""
    ranks = [ev.advantage(a, 0.3, "rank") for a in PR.ARTS]
    return {
        "gruppe_loeser": [ev.rule_field(a, "kleinste", "gruppe") for a in PR.ARTS],
        "gruppe_beste": [ev.best_cover_summary(a)["gruppe_beste"] for a in PR.ARTS],
        "alone": [100 * ev.advantage(a, 0.3, "alone")["vorsprung"] for a in PR.ARTS],
        "hit": [100 * ev.advantage(a, 0.3, "hit")["vorsprung"] for a in PR.ARTS],
        "rank": [a["vorsprung"] for a in ranks],
        "rank_gegner": [a["gegner_wert"] for a in ranks],                            # was der gewählte Gegner prüft: die Vergleichsbasis
        "rank_anteil": [100 * a["vorsprung"] / a["gegner_wert"] for a in ranks],
    }


def _rank_gain_phrase(values) -> str:
    low, high = min(values), max(values)
    if low >= 0:
        return f"bis zum Fehler musste man aber im Mittel nur {ev.fmt(low)} bis {ev.fmt(high)} Klassen weniger prüfen"
    if high <= 0:
        return f"bis zum Fehler musste man aber im Mittel {ev.fmt(-high)} bis {ev.fmt(-low)} Klassen mehr prüfen"
    return f"bis zum Fehler lag der Unterschied aber im Mittel zwischen {ev.fmt(-low)} Klassen mehr und {ev.fmt(high)} Klassen weniger"


def core_message() -> str:
    n = core_numbers()
    share = f"{ev.fmt(min(n['rank_anteil']), 1)} bis {ev.fmt(max(n['rank_anteil']), 0)} %"
    return (
        "**Jede Codestelle einmal auszuführen genügt nicht, um einen Fehler einzugrenzen: Bei der kleinsten solchen Testauswahl, die der Löser nannte, lag die "
        "fehlerhafte Klasse in erfundenen Programmen (jede Klasse gleich oft als Fehlerstelle) im Mittel in einer Gruppe von "
        f"{_range(n['gruppe_loeser'])} Stellenklassen, die kein Ergebnis dieser Tests trennen kann (die am besten trennende gleich "
        f"kleine: {_range(n['gruppe_beste'])}). Tests, die jedes Klassenpaar trennen, beseitigen diese Gruppen. Wie viel das bei zufällig bestehenden Tests bringt, hängt "
        "davon ab, was man zählt und wogegen. Verglichen mit gleich vielen anders gewählten Tests, den Gegner für jedes Maß eigens gewählt, stand der Fehler "
        f"{_range(n['alone'], 0)} Punkte öfter allein auf Platz 1; {_rank_gain_phrase(n['rank'])} (der dafür gewählte Gegner prüfte im Mittel "
        f"{_range(n['rank_gegner'], 1)} Klassen; die Ersparnis sind {share} davon).**"
    )


def same_opponent_conditions() -> str:
    """Die Gegner sind je Maß gewählt; hier stehen beide Zählweisen gegen denselben Gegner nebeneinander."""
    s = same_opponent_gains()
    return (f"Die beiden Zahlen der Kernbotschaft haben verschiedene Gegner: Bei „allein auf Platz 1“ war es in allen drei Bauarten „{ME.RULE_NAMES[SAME_OPPONENT]}“. "
            f"Gegen denselben Gegner prüft man mit der trennenden Auswahl {_range(s['rank'], 2)} Klassen weniger ({_range(s['rank_anteil'], 0)} % der "
            f"{_range(s['rank_gegner'], 1)} Klassen, die er prüft).")


def fresh_conditions() -> str:
    """Satz zu den frischen Programmen: wie groß ist dort der Vorsprung in den geprüften Klassen?"""
    gains = {a: ev.advantage(a, 0.3, "rank", "frisch")["vorsprung"] for a in PR.ARTS}
    gone = [a for a, g in gains.items() if g < ev.SAME_RANK]
    if not gone:
        return f"Auf frischen Programmen (200 bis 229) blieb der Vorsprung in den geprüften Klassen {_range(list(gains.values()), 2)} Klassen."
    flat = " und ".join(f"in Bauart {a} bei {ev.fmt(gains[a])} Klassen" for a in gone)
    others = ", ".join(f"{a} {ev.fmt(g)}" for a, g in gains.items() if a not in gone)
    rest = f" (Bauart {others})" if others else ""
    return f"Auf den Programmen 200 bis 229 lag er {flat}{rest}."


def flat_conditions() -> str:
    """Satz zu den Bauarten, in denen der Vorsprung in den geprüften Klassen schon auf den Messprogrammen praktisch null war."""
    parts = []
    for art in PR.ARTS:
        a = ev.advantage(art, 0.3, "rank")
        if a["vorsprung"] < ev.SAME_RANK:
            parts.append(f"Gegen den für die geprüften Klassen gewählten Gegner betrug der Vorsprung in Bauart {art} schon auf diesen Programmen nur "
                         f"{ev.fmt(a['vorsprung'])} Klassen ({a['besser']}-mal besser, {a['schlechter']}-mal schlechter).")
    return " ".join(parts)


def core_conditions() -> str:
    base = ("Gemessen bei genau einem Fehler, 30 % zufällig bestehenden Tests (q = 0,3), Ochiai, je Bauart 30 Programme (0 bis 29), Gegner je Maß auf eigenen "
            "Programmen (100 bis 129) gewählt.")
    return " ".join(part for part in (base, flat_conditions(), fresh_conditions(), same_opponent_conditions()) if part)


def certain_gap() -> str:
    """Bei sicher scheiternden Tests, derselbe Gegner in beiden Zahlen: Wie oft steht der Fehler allein oben, und wie viele Klassen prüft man im Mittel?"""
    alone = [100 * ev.rule_mean(a, "verschiedenste", 0.0, "alone") for a in PR.ARTS]
    rank = [ev.rule_mean(a, "verschiedenste", 0.0, "rank") for a in PR.ARTS]
    return (f"Bei sicher scheiternden Tests (q = 0) stand der Fehler mit „verschiedenste Tests“ nur in {_range(alone, 1)} % der Fälle allein auf Platz 1; "
            f"bis zu ihm waren im Mittel trotzdem nur {_range(rank, 2)} Klassen zu prüfen (trennend: 1,00). Die übrigen Klassen oben sind schnell durchgeprüft.")


def _slash(values, digits: int) -> str:
    return " / ".join(ev.fmt(v, digits) for v in values)


def measure_trap() -> str:
    n = core_numbers()
    s = same_opponent_gains()
    chosen = ", ".join(f"„{ME.RULE_NAMES[ev.advantage(a, 0.3, 'rank')['gegner']]}“ ({a})" for a in PR.ARTS)
    lines = [
        "**Dieselben Läufe sehen je nach Zählweise sehr verschieden aus.** Gegen **denselben Gegner** „verschiedenste Tests“ (bei Trefferchance und „allein auf "
        f"Platz 1“ in allen drei Bauarten der gewählte) steht der Fehler mit der trennenden Auswahl {_range(s['alone'], 0)} Punkte öfter allein auf Platz 1, und man "
        f"prüft bis zum Fehler {_slash(s['rank'], 2)} Klassen weniger (A / B / C), das sind {_slash(s['rank_anteil'], 0)} % dessen, was dieser Gegner prüft. "
        f"Für die geprüften Klassen wurden andere Gegner gewählt: {chosen}. Gegen sie bleiben {_slash(n['rank'], 2)} Klassen ({_slash(n['rank_anteil'], 1)} %), "
        f"während „allein auf Platz 1“ auch gegen sie groß bleibt ({_slash(alone_against_rank_opponents(), 1)} Punkte).",
        "",
        "„Allein auf Platz 1“ zählt jeden Gleichstand als Fehlschlag. Eine trennende Auswahl hat bei sicher scheiternden Tests per Konstruktion keine Gleichstände "
        "ganz oben; in diesem Fall belohnt das Maß ihre Bauart. Die geprüften Klassen zählen den Suchaufwand: " + certain_gap(),
        "",
        "| Vorsprung der trennenden Auswahl, q = 0,3 | Bauart A | Bauart B | Bauart C |",
        "|---|---|---|---|",
        "| geprüfte Klassen weniger, gegen „verschiedenste Tests“ | " + " | ".join(ev.fmt(v) for v in s["rank"]) + " |",
        "| Trefferchance (Punkte), gegen „verschiedenste Tests“ (dafür gewählt) | " + " | ".join(ev.fmt(v, 1) for v in n["hit"]) + " |",
        "| allein auf Platz 1 (Punkte), gegen „verschiedenste Tests“ (dafür gewählt) | " + " | ".join(ev.fmt(v, 1) for v in n["alone"]) + " |",
        "| geprüfte Klassen weniger, gegen den dafür gewählten Gegner (nicht „verschiedenste Tests“ in " + ", ".join(
            a for a in PR.ARTS if ev.advantage(a, 0.3, "rank")["gegner"] != SAME_OPPONENT) + ") | " + " | ".join(ev.fmt(v) for v in n["rank"]) + " |",
        "| allein auf Platz 1 (Punkte), gegen den für die geprüften Klassen gewählten Gegner | " + " | ".join(ev.fmt(v, 1) for v in alone_against_rank_opponents()) + " |",
    ]
    return "\n".join(lines)


def advantage_table(q: float, role: str) -> str:
    lines = ["| Bauart | Maß | gewählter Gegner | trennend | Gegner | Vorsprung | besser / schlechter (von 30) | Vorsprung gegen den je Programm besten |",
             "|---|---|---|---|---|---|---|---|"]
    for art in PR.ARTS:
        for measure, label in (("rank", "geprüfte Klassen"), ("hit", "Trefferchance"), ("alone", "allein auf Platz 1")):
            a = ev.advantage(art, q, measure, role)
            if measure == "rank":
                show = (ev.fmt(a["trennend"]), ev.fmt(a["gegner_wert"]), ev.fmt(a["vorsprung"]) + " Klassen weniger", ev.fmt(a["vorsprung_je_programm_bester"]))
            else:
                show = (ev.pct(a["trennend"]), ev.pct(a["gegner_wert"]), ev.fmt(100 * a["vorsprung"], 1) + " Punkte", ev.fmt(100 * a["vorsprung_je_programm_bester"], 1))
            lines.append(f"| {art} | {label} | {ME.RULE_NAMES[a['gegner']]} | {show[0]} | {show[1]} | {show[2]} | {a['besser']} / {a['schlechter']} | {show[3]} |")
    return "\n".join(lines)


def rule_table(art: str, q: float, role: str) -> str:
    lines = ["| Auswahl | Tests | Gruppe gleicher Spalte | Klassen abgedeckt | geprüfte Klassen | Trefferchance | allein auf Platz 1 | unter den ersten 3 |",
             "|---|---|---|---|---|---|---|---|"]
    for rule in ("trennend",) + ME.OPPONENTS + ("gierig", "kleinste"):
        rank, hit, alone, top3 = (ev.rule_mean(art, rule, q, m, role) for m in L.MEASURES)
        lines.append(f"| {ME.RULE_NAMES[rule]} | {ev.fmt(ev.rule_field(art, rule, 'tests', role))} | {ev.fmt(ev.rule_field(art, rule, 'gruppe', role))} | "
                     f"{ev.pct(ev.rule_field(art, rule, 'abgedeckt', role))} | {ev.fmt(rank)} | {ev.pct(hit)} | {ev.pct(alone)} | {ev.pct(top3)} |")
    return "\n".join(lines)


GROUP_NOTE = ("„Gruppe gleicher Spalte“: Größe der Gruppe, in der die fehlerhafte Klasse liegt, im Mittel über alle Klassen als Fehlerstelle (große Gruppen zählen "
              "damit öfter als im schlichten Mittel der Gruppengrößen).")


def cover_table(rows) -> str:
    lines = ["| Überdeckung | Tests | Gruppe gleicher Spalte | offene Paare | geprüfte Klassen (q = 0,3) | Trefferchance | allein auf Platz 1 |", "|---|---|---|---|---|---|---|"]
    for name, suite, values in rows:
        lines.append(f"| {name} | {', '.join(f't{t}' for t in suite)} | {ev.fmt(values['gruppe'])} | {values['offen']} | {ev.fmt(values['rank'])} | "
                     f"{ev.pct(values['hit'])} | {ev.pct(values['alone'])} |")
    return "\n".join(lines)


def ties_frozen(art: str) -> str:
    best = ev.best_cover_summary(art)
    spread = ev.separating_spread(art)
    return (f"**Eingefroren, Bauart {art}, Programme 0 bis 29:** Bei der Überdeckung, die der Löser nannte, lag die fehlerhafte Klasse im Mittel in einer Gruppe von "
            f"{ev.fmt(best['gruppe_loeser'])} Klassen, bei der am besten trennenden gleich kleinen in einer von {ev.fmt(best['gruppe_beste'])} "
            f"({best['bewiesen']} von {best['programme']} im Knotenbudget bewiesen). "
            f"Unter gleich kleinen **trennenden** Auswahlen aus {ME.VARIANTS} Spaltenreihenfolgen lag „allein auf Platz 1“ je Programm im Mittel zwischen "
            f"{ev.pct(spread['alone_schlechteste'])} (schlechteste) und {ev.pct(spread['alone_beste'])} (beste), die geprüften Klassen zwischen "
            f"{ev.fmt(spread['rank_beste'])} und {ev.fmt(spread['rank_schlechteste'])}. Diese Spanne von {ev.fmt(spread['rank_schlechteste'] - spread['rank_beste'])} "
            "Klassen ist die Spanne **je Programm**, im Mittel über die Programme. Nimmt man je Programm die Auswahl mit derselben Nummer (1 bis "
            f"{spread['vorsprung_faelle']}) und mittelt über die Programme, lag der Vorsprung gegen den gewählten Gegner in allen {spread['vorsprung_faelle']} Fällen "
            f"zwischen {ev.fmt(spread['vorsprung_min'])} und "
            f"{ev.fmt(spread['vorsprung_max'])} Klassen (Wahl des Lösers: {ev.fmt(ev.advantage(art, 0.3, 'rank')['vorsprung'])}). Es ist eine Stichprobe der gleich "
            "kleinen Auswahlen, nicht alle.")


def alarm_table(art: str) -> str:
    lines = [f"**Eingefroren, Bauart {art}** (q = 0,3, je Klasse {ME.ALARM_DRAWS} gezogene Ausgänge, Mittel über 30 Programme): geprüfte Klassen, in Klammern allein auf Platz 1.",
             "", "| Auswahl | r | " + " | ".join(L.FORMULA_NAMES[f] for f in L.FORMULAS) + " | Programme, in denen Naish2 mehr prüfen lässt als Ochiai |",
             "|---|---|" + "---|" * (len(L.FORMULAS) + 1)]
    for suite, name in (("trennend", "kleinste trennende"), ("zufall40", "40 Zufallstests"), ("vorrat", "ganzer Vorrat")):
        for rate in ME.ALARM_RATES:
            s = ev.alarm_summary(art, suite, rate)
            cells = " | ".join(f"{ev.fmt(s[f][0])} ({ev.pct(s[f][1])})" for f in L.FORMULAS)
            lines.append(f"| {name} | {ev.fmt(rate)} | {cells} | {s['naish_schlechter']} von {s['programme']} |")
    return "\n".join(lines)


def chain_note() -> str:
    c = ev.chain_check()
    return (
        "**Der Satz ohne Fehlalarme** (genau ein Fehler, nur ausführende Tests scheitern, mindestens ein Test scheitert): Unter den Klassen, die in allen gescheiterten Tests "
        "vorkommen, ordnen alle vier Formeln nach der Zahl bestandener Tests; eine Klasse, die in nur einem Teil der gescheiterten Tests vorkommt, liegt bei Naish2 nie, bei "
        "den weiteren der Reihe nach höchstens bis zu einer größeren Grenze mindestens gleichauf. In der Messung ohne Fehlalarme war die Kette in "
        f"{c['kette_verletzt']} von {thousands(c['kette_vergleiche'])} Vergleichen verletzt (er folgt aus dem Modell, die Messung prüft nur den Code). "
        f"**Keine Formel ist gegen alle die beste:** Russel-Rao (nur die Zahl gescheiterter Tests mit der Klasse) lag in {thousands(c['rr_besser'])} von {thousands(c['faelle'])} Ziehungen "
        f"vor Naish2, Naish2 in {thousands(c['naish_besser'])} vor Russel-Rao. Yoo, Xie, Kuo, Chen und Harman (Forschungsbericht RN/14/14, in Auszügen gelesen) beweisen unter ihren Voraussetzungen, dass es keine "
        "Formel gibt, die allen anderen nie unterlegen ist; nach ihrer Darstellung haben Xie, Chen, Kuo und Xu (2013) außerdem eine Rangordnung unter 30 Formeln bewiesen. "
        "Die Demo beansprucht die Kette nicht als eigenen Fund."
    )


PAIR_OPPONENTS = ("verschiedenste", "seltenste", "zusaetzlich")      # die mit zwei Fehlern gemessenen Gegner gleicher Größe wie die trennende


def pair_gain_programs(opponent: str, art: str) -> tuple[list[float], list[float]]:
    """Je Programm der Vorsprung der trennenden Auswahl in geprüften Klassen: mit einem Fehler (alle Klassen) und mit zwei Fehlern (bis zum ersten)."""
    one = [ME.value_of(r, opponent, 0.3, "rank") - ME.value_of(r, "trennend", 0.3, "rank") for r in ev.records(art)]
    first = FA.PAIR_MEASURES.index("first_rank")
    two = [r["regeln"][opponent]["werte"]["0.3"][first] - r["regeln"]["trennend"]["werte"]["0.3"][first] for r in ev.load_table()["paare"][art]]
    return one, two


def pair_gains(opponent: str = SAME_OPPONENT) -> dict:
    """Vorsprung der trennenden Auswahl vor einem Gegner, mit einem und mit zwei Fehlern, q = 0,3: geprüfte Klassen (Mittel über die Programme)."""
    result = {}
    for art in PR.ARTS:
        one, two = pair_gain_programs(opponent, art)
        result[art] = (ME.mean(one), ME.mean(two))
    return result


def strongest_with_two_faults() -> list[str]:
    """Je Bauart der Gegner unter PAIR_OPPONENTS, mit dem man bei zwei Fehlern am wenigsten prüft (im Rückblick auf denselben Programmen)."""
    return [min(PAIR_OPPONENTS, key=lambda o: ev.pair_summary(a, o, 0.3)["first_rank"]) for a in PR.ARTS]


def pair_opponent_table() -> str:
    lines = ["| Gegner gleicher Größe (geprüfte Klassen weniger: ein Fehler → zwei Fehler; in Klammern besser / schlechter mit zwei Fehlern) | Bauart A | Bauart B | Bauart C |",
             "|---|---|---|---|"]
    for opponent in PAIR_OPPONENTS:
        cells = []
        for art in PR.ARTS:
            one, two = pair_gain_programs(opponent, art)
            cells.append(f"{ev.fmt(ME.mean(one))} → {ev.fmt(ME.mean(two))} ({sum(d > 1e-12 for d in two)}/{sum(d < -1e-12 for d in two)})")
        lines.append(f"| {ME.RULE_NAMES[opponent]} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def pair_dependence() -> str:
    """Ob zwei Fehler den Vorsprung verkleinern, hängt am Gegner: der Satz dazu, aus den Tabellen gebildet."""
    smaller = [o for o in PAIR_OPPONENTS if all(two < one for one, two in pair_gains(o).values())]
    larger = [o for o in PAIR_OPPONENTS if all(two > one for one, two in pair_gains(o).values())]

    def names(group):
        return " und ".join(f"„{ME.RULE_NAMES[o]}“" for o in group)

    strongest = strongest_with_two_faults()
    if len(set(strongest)) == 1:
        top = f"Mit zwei Fehlern prüfte unter diesen drei Gegnern in allen drei Bauarten „{ME.RULE_NAMES[strongest[0]]}“ am wenigsten"
    else:
        top = "Mit zwei Fehlern prüfte unter diesen drei Gegnern am wenigsten " + ", ".join(f"„{ME.RULE_NAMES[o]}“ ({a})" for a, o in zip(PR.ARTS, strongest))
    single = ", ".join(f"„{ME.RULE_NAMES[ev.advantage(a, 0.3, 'rank')['gegner']]}“ ({a})" for a in PR.ARTS)
    return (f"**Ob zwei Fehler den Vorsprung verkleinern, hängt am Gegner:** Gegen {names(smaller)} wurde er in allen drei Bauarten kleiner, gegen {names(larger)} in "
            f"allen drei Bauarten größer. {top} (so im Rückblick auf denselben Programmen bestimmt); mit einem Fehler waren für die geprüften Klassen gewählt: {single}. "
            "„Zweifach abdecken“ und „kleinste Überdeckung + Zufallstests“ sind mit zwei Fehlern nicht gemessen.")


def pair_text() -> str:
    unique = [ev.pair_summary(a, "trennend", 0.0)["eindeutig"] for a in PR.ARTS]
    nested = [ev.nested_share(a) for a in PR.ARTS]
    return (f"{pair_dependence()}\n\n{pair_opponent_table()}\n\n"
            f"q = 0,3, Programme 0 bis 29; mit einem Fehler über alle Klassen gemittelt, mit zwei Fehlern bis zum **ersten** der beiden, je bis {ME.PAIR_LIMIT} "
            f"Klassenpaare je Programm. Bei sicher scheiternden Tests hatten mit der trennenden Auswahl im Mittel nur {ev.pct(min(unique))} bis "
            f"{ev.pct(max(unique))} der gezogenen Paare ein Muster, das keine andere Fehlermenge mit einer oder zwei Klassen erzeugt. "
            f"{ev.pct(min(nested))} bis {ev.pct(max(nested))} der gezogenen Paare waren **verschachtelt**: Jeder Test mit der einen Klasse führt auch die andere aus; bei "
            "q = 0 kann dann keine Testauswahl sie vom einzelnen Fehler unterscheiden.")


def pair_table() -> str:
    lines = ["| Bauart | Auswahl | Tests | geprüfte Klassen bis zum ersten Fehler (q = 0,3) | Platz 1 trifft einen der beiden (q = 0,3) | beide echt vorn (q = 0,3) | Paar mit eigenem Muster (q = 0) |",
             "|---|---|---|---|---|---|---|"]
    for art in PR.ARTS:
        for rule in ME.PAIR_RULES:
            s = ev.pair_summary(art, rule, 0.3)
            lines.append(f"| {art} | {ME.RULE_NAMES[rule]} | {ev.fmt(s['tests'], 1)} | {ev.fmt(s['first_rank'])} | {ev.pct(s['one_top'])} | {ev.pct(s['both_ahead'])} | {ev.pct(s['eindeutig'])} |")
    return "\n".join(lines)


LIMITS_MARKDOWN = """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Genau ein Fehler.** | Zwei Fehler können wie einer aussehen; verschachtelte sind bei sicher scheiternden Tests nie unterscheidbar (Experiment 5). | – |
| **Ein Test ohne Fehlerausführung scheitert nie.** | Mit Fehlalarmen gilt der Satz zur Rangfolge der Formeln nicht mehr (Experiment 4). | – |
| **Die Testauswahl steht vorab fest.** | Wer den nächsten Test nach den bisherigen Ergebnissen wählt, spielt ein anderes Spiel; es wird hier nicht gerechnet. | [Nächster Test mit Kosten](https://github.com/sebastian-hanisch/diagnose-testfolge-demo) |
| **Die Abdeckung jedes Tests ist vorab bekannt.** | Hier ist sie vorab bekannt; wie gut man sie in echten Projekten kennt, untersucht die Seite nicht. | – |
| **Tests sind Programmpfade, nicht frei entworfen.** | Dürfte man die „Tests“ frei entwerfen, wie bei Prüfbits eines Codes, ließe sich die untere Schranke erreichen. | [Prüfbits und Positionen](https://github.com/sebastian-hanisch/codes-strategie-demo) |
| **Erfundene Programme.** | Über echte Programme, Fehler oder Testsuiten sagt die Seite nichts. | – |
"""

ASSUMPTIONS_MARKDOWN = """**Annahmen:** erfundene Programme dreier Bauarten mit 12 bis 40 Klassen und einem Vorrat von 300 zufälligen Ausführungen; genau ein Fehler (außer im Experiment mit zwei), in einer gleichverteilt gewählten Klasse; nur Tests, die ihn ausführen, scheitern (außer im Experiment mit Fehlalarmen); Ausgänge je Test unabhängig; die Abdeckung jedes Tests ist vorab bekannt.

**Grenzen:** Keine Aussage über echte Programme, Fehler oder Testsuiten. „Allein auf Platz 1“ heißt nicht „gefunden und behoben“. Auslassungsfehler (fehlender Code) kommen nicht vor. Die Wahl der drei Bauarten ist eine Entscheidung dieser Demo.

**Bekannte Probleme und Unsicherheiten:** Die Maße über viele Programme sind Mittel über 30 erfundene Programme je Bauart, kein Nachweis für andere. Die kleinste trennende Auswahl wird mit Knotenbudget gesucht; ohne Beweis heißt sie „beste gefundene“. Welche von mehreren gleich kleinen Auswahlen HiGHS nennt, kann je nach Version verschieden sein. HiGHS schreibt bei diesen Aufgaben gelegentlich eine Meldung auf die Standardausgabe; ihre Ursache ist nicht untersucht. An kleinen Aufgaben vergleichen die Orakel-Tests die Ergebnisse des Lösers mit allen Teilmengen."""

MATH_INTRO = """**Lesehilfe.** *Gegeben:* eine Matrix, welcher Test welche Klasse ausführt, und die Ergebnisse einer Testauswahl. *Gesucht:* eine Auswahl, deren Ergebnisse die fehlerhafte Klasse möglichst gut eingrenzen, und eine Rangfolge der Klassen nach Verdacht.

| Symbol | Bedeutung |
|---|---|
| $K$ | Zahl der Klassen |
| $a_{tc}$ | 1, wenn Test $t$ die Klasse $c$ ausführt |
| $x_t$ | 1, wenn Test $t$ ausgewählt ist |
| $S$ | die ausgewählten Tests |
| $F$, $P$ | Zahl der gescheiterten und bestandenen Tests in $S$ |
| $e_f$, $e_p$ | gescheiterte und bestandene Tests in $S$, die die Klasse ausführen |
| $q$ | Wahrscheinlichkeit, dass ein Test mit dem Fehler trotzdem besteht |
| $r$ | Wahrscheinlichkeit eines Fehlalarms |
"""

MATH_MARKDOWN = r"""
**Kleinste Überdeckung.**

$$
\min \sum_{t} x_t \quad \text{mit} \quad \sum_{t} a_{tc}\, x_t \ge 1 \ \text{für alle Klassen } c, \qquad x_t \in \{0,1\}.
$$

**Trennende Auswahl** (Testmengenproblem): zusätzlich trennt für jedes Paar $c < d$ mindestens ein gewählter Test die beiden.

$$
\sum_{t} \left| a_{tc} - a_{td} \right| x_t \ge 1 \quad \text{für alle } c < d.
$$

**Untere Schranke.** $m$ Tests geben jeder Klasse ein Muster aus $m$ Bits; die $K$ Muster müssen verschieden und ungleich null sein.

$$
m \ge \lceil \log_2 (K+1) \rceil.
$$

**Verdachtsformeln.**

$$
\text{Ochiai} = \frac{e_f}{\sqrt{F\,(e_f+e_p)}}
$$

$$
\text{Tarantula} = \frac{e_f/F}{e_f/F + e_p/P}
$$

$$
\text{Jaccard} = \frac{e_f}{F + e_p}
$$

$$
\text{Naish2} = e_f - \frac{e_p}{P+1}
$$

Russel-Rao ordnet allein nach $e_f$. Nenner null ergibt den Wert null; ohne bestandene Tests zählt bei Tarantula $e_p/P$ als null.

**Geprüfte Klassen bis zum Fehler.** Liegen $g$ Klassen echt über der Fehlerklasse und haben $h$ Klassen (sie mitgezählt) ihren Wert, ist der Rang bei zufälliger Reihenfolge der Gleichstände

$$
g + \frac{h+1}{2},
$$

und ohne gescheiterten Test $(K+1)/2$.

**Rangsatz.** Gibt es genau einen Fehler, scheitern nur Tests, die ihn ausführen, und scheitert mindestens einer, dann gilt für den Rang der Fehlerklasse: Naish2 $\le$ Ochiai $\le$ Jaccard $\le$ Tarantula. *Beweisidee:* Die Fehlerklasse hat $e_f = F$. Unter Klassen mit $e_f = F$ ordnen alle vier nach $e_p$. Eine Klasse mit $e_f = x F$, $0 < x < 1$, liegt nur dann mindestens gleichauf, wenn ihr $e_p$ höchstens eine Grenze ist ($e$ = $e_p$ der Fehlerklasse): bei Naish2 nie, bei Jaccard $x e - (1-x) F$, bei Ochiai $x$ mal diese Grenze, bei Tarantula $x e$. Die zugehörigen Mengen sind ineinander geschachtelt; bei $x = 0$ liegt die Klasse immer darunter.

**Zwei Fehler.** Ein Test, der $h$ der beiden Fehler ausführt, scheitert mit Wahrscheinlichkeit $1 - q^h$.

**Literatur.** S. Yoo, X. Xie, F.-C. Kuo, T. Y. Chen, M. Harman, Forschungsbericht RN/14/14, https://coinse.github.io/publications/pdfs/Yoo2014fv.pdf (in Auszügen gelesen: Annahmen, Definitionen und der Satz, dass keine Verdachtsformel allen anderen nie unterlegen ist). X. Xie, T. Y. Chen, F.-C. Kuo, B. Xu, ACM TOSEM 22(4), 2013 (zitiert nach Yoo u. a.: Rangordnung unter 30 Formeln). B. Baudry, F. Fleurey, Y. Le Traon, *Improving Test Suites for Efficient Fault Localization*, ICSE 2006, https://inria.hal.science/inria-00542783: Anweisungen, die dieselben Testfälle ausführen, kann die Diagnose nicht unterscheiden; die Autoren nennen eine solche Gruppe „dynamic basic block“ (hier: Gruppe gleicher Spalte) und wollen die Testmenge so wählen, dass möglichst viele davon entstehen. Spektrumbasierte Fehlerlokalisierung und das Testmengenproblem sind bekannt; eigen sind die Zahlen auf diesen erfundenen Programmen.
"""
