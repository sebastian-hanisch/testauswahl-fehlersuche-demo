"""Konstanten: Regler-Grenzen, Auswahlen, Farben, Budgets, Beispielszenarien und feste Texte."""

PROGRAM_MAX, DEFAULT_PROGRAM = 999, 0
Q_MIN, Q_MAX, DEFAULT_Q = 0.0, 0.6, 0.3
Q_STEP = 0.05
OUTCOME_SEED_MAX, DEFAULT_OUTCOME_SEED = 999999, 0
FAULT_MAX = 40                       # Klassen werden ab 1 gezählt; ein Programm hat 12 bis 40
DEFAULT_FAULT2 = 5                   # zweite Klasse für Experiment 5
DEFAULT_ART = "A"

# Auswahlen in Experiment 1
SUITE_COVER, SUITE_GREEDY, SUITE_SMALLEST, SUITE_DIVERSE = "kleinste", "gierig", "trennend", "verschiedenste"
SUITES = (SUITE_COVER, SUITE_GREEDY, SUITE_SMALLEST, SUITE_DIVERSE)
SUITE_NAMES = {SUITE_COVER: "kleinste Überdeckung", SUITE_GREEDY: "gierig trennend", SUITE_SMALLEST: "kleinste trennende (auf Knopfdruck)",
               SUITE_DIVERSE: "verschiedenste Tests"}
DEFAULT_SUITE = SUITE_GREEDY
SUITE_HELP = {
    SUITE_COVER: "Kleinste Testauswahl, die jede Klasse mindestens einmal ausführt (HiGHS). Zum Trennen ist sie nicht gebaut.",
    SUITE_GREEDY: "Wählt immer den Test, der die meisten noch offenen Klassen und Klassenpaare erledigt. Trennt alles, ist aber nicht bewiesen die kleinste.",
    SUITE_SMALLEST: "Kleinste Testauswahl, die jede Klasse ausführt und jedes Klassenpaar trennt (HiGHS mit Knotenbudget).",
    SUITE_DIVERSE: "Erst ein Test mit den meisten Klassen, dann immer der mit dem größten Mindestabstand zu den gewählten. Kennt kein Trennziel.",
}
NODE_LIMIT_APP = 1000                # Knotenbudget der Live-Rechnung auf Knopfdruck
NODE_LIMIT_BEST_COVER_APP = 1000
NODE_LIMIT_FAST = 20_000             # kleinste Überdeckung: sehr schnell, großzügiges Budget

# Experiment 2
LIVE_OPPONENTS = ("verschiedenste", "seltenste")
# Experiment 4
ALARM_RATES = (0.0, 0.01, 0.02, 0.05, 0.10)
E4_SUITES = (SUITE_GREEDY, "zufall40", "vorrat")
E4_SUITE_NAMES = {SUITE_GREEDY: "gierig trennend", "zufall40": "40 Zufallstests", "vorrat": "ganzer Vorrat (300 Tests)"}
E4_DEFAULT_SUITE = "vorrat"
E4_DRAWS = 200

MEASURE_NAMES = {"rank": "geprüfte Klassen bis zum Fehler (Mittel, kleiner ist besser)", "hit": "Trefferchance beim Griff unter die Höchsten",
                 "alone": "Fehlerklasse allein auf Platz 1", "top3": "unter den ersten 3 geprüften"}
ALONE_WARNING = "Allein auf Platz 1 zählt jeden Gleichstand als Fehlschlag und begünstigt Auswahlen, die Gleichstände von vornherein ausschließen."

# Farben (in allen Ansichten gleich)
COLOR_EMPTY = "#f2f2f2"
COLOR_EXECUTED = "#4c78a8"
COLOR_FAULT = "#b2182b"
COLOR_SECOND_FAULT = "#e08214"
COLOR_FAILED = "#d73027"
COLOR_PASSED = "#1a9850"
GROUP_COLORS = ("#8dd3c7", "#ffffb3", "#bebada", "#fb8072", "#80b1d3", "#fdb462", "#b3de69", "#fccde5", "#bc80bd", "#ccebc5", "#ffed6f", "#d9d9d9")


def _preset(art, program, suite=DEFAULT_SUITE, fault=1, q=DEFAULT_Q, oseed=0, opponent="verschiedenste", alarm=0.0, e4suite=E4_DEFAULT_SUITE, fault2=DEFAULT_FAULT2, e5suite="e1"):
    return {"art": art, "program": program, "suite": suite, "fault": fault, "q": q, "oseed": oseed, "opponent": opponent, "alarm": alarm, "e4suite": e4suite,
            "fault2": fault2, "e5suite": e5suite}


# Beispielszenarien: je Merkmal der kleinste passende Programm-Seed (darin die kleinste Klasse bzw. der kleinste Ausgang), gesucht mit tools/tfs_make_tables.py --presets
PRESETS = {
    "Trennend, ein Fehler": _preset("A", 0),
    "Alles abgedeckt, wenig eingegrenzt": _preset("B", 0, suite=SUITE_COVER, q=0.0),
    "Gleich viele, anders gewählt": _preset("C", 8),
    "Fehlalarm kippt die Formel": _preset("A", 0, oseed=2, alarm=0.02),
    "Zwei Fehler wie einer": _preset("A", 0, fault=7, fault2=16),
    "Verschachtelte Fehler": _preset("A", 0, fault2=2, e5suite="vorrat"),
}
PRESET_HELP = {
    "Trennend, ein Fehler": "Startfall: Mit der gierig trennenden Auswahl steht die fehlerhafte Klasse in diesem Lauf allein auf Platz 1.",
    "Alles abgedeckt, wenig eingegrenzt": "Die kleinste Überdeckung führt alles aus, aber die fehlerhafte Klasse teilt Platz 1 mit vielen Klassen gleicher Spalte.",
    "Gleich viele, anders gewählt": "Nach diesem Merkmal ausgewählt (gierig trennend gegen „verschiedenste Tests“): „allein auf Platz 1“ spricht deutlich für die trennende Auswahl, die geprüften Klassen sind fast gleich.",
    "Fehlalarm kippt die Formel": "Ein Test scheitert ohne Fehler: In diesem Lauf stellt Naish2 die Fehlerklasse hinter Ochiai (Experiment 4, ganzer Vorrat).",
    "Zwei Fehler wie einer": "Zwei Fehler erzeugen mit der gierig trennenden Auswahl dasselbe Muster wie ein einzelner dritter (Experiment 5).",
    "Verschachtelte Fehler": "Jeder Test mit der einen Klasse führt auch die andere aus, die nicht in jedem Test läuft: Auch der ganze Vorrat kann sie bei sicher scheiternden Tests nicht von einem Fehler unterscheiden (Experiment 5).",
}
