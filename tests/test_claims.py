"""Jede Zahl der README: aus den eingefrorenen Tabellen; dazu Stichproben neu gerechnet und Regeln für die Texte."""

import re
import sys
from pathlib import Path

import pytest

import tfs_evaluation as ev
import tfs_localize as L
import tfs_measure as ME
import tfs_programs as PR
import tfs_texts as TX
from conftest import hand_matrix, suite

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
T = ev.load_table()
ARTS = PR.ARTS


def three(values, digits=2):
    return " / ".join(ev.fmt(v, digits) for v in values)


def test_table_covers_90_measured_and_270_programs():
    for art in ARTS:
        assert [r["seed"] for r in ev.records(art, "mess")] == list(ME.MEASURED)
        assert [r["seed"] for r in ev.records(art, "abstimm")] == list(ME.TUNING)
        assert [r["seed"] for r in ev.records(art, "frisch")] == list(ME.FRESH)
        assert len(T["gleichstand"][art]) == len(T["alarm"][art]) == len(T["paare"][art]) == 30
    assert sum(ev.proven_counts(a, role)[1] for a in ARTS for role in ("abstimm", "mess", "frisch")) == 270
    assert sum(ev.proven_counts(a, role)[0] for a in ARTS for role in ("abstimm", "mess", "frisch")) == 270


def test_check_of_one_program_has_no_deviation():
    sys.path.insert(0, str(ROOT / "tools"))
    from tfs_make_tables import check_program

    assert check_program(T, "A", 0) == []


def test_core_message_and_conditions_are_in_the_readme():
    assert TX.core_message() in README
    assert TX.core_conditions() in README
    n = TX.core_numbers()
    assert (TX._range(n["gruppe_loeser"]), TX._range(n["gruppe_beste"])) == ("2,3 bis 9,3", "2,0 bis 7,8")
    assert TX._range(n["alone"], 0) == "16 bis 27" and TX._range(n["rank"], 2) == "0,01 bis 0,32"
    # Vergleichsbasis der ersparten Klassen ist, was der dafür gewählte Gegner prüft, nicht die Zahl aller Klassen
    assert TX._range(n["rank_gegner"], 1) == "2,7 bis 3,1"
    assert (ev.fmt(min(n["rank_anteil"]), 1), ev.fmt(max(n["rank_anteil"]), 0)) == ("0,3", "11")
    assert "er prüfte" not in TX.core_message().replace("Gegner prüfte", "")
    assert "die Ersparnis sind 0,3 bis 11 % davon" in TX.core_message() and "von im Mittel 18 bis 22 Klassen" not in TX.core_message()
    assert "Bauart A bei 0,00 Klassen (Bauart B 0,31, C 0,30)" in TX.core_conditions() and "verschwand" not in TX.core_conditions()


def test_same_opponent_comparison_in_app_and_readme():
    """Beide Zählweisen gegen denselben Gegner „verschiedenste Tests“; die je Maß gewählten Gegner stehen getrennt und benannt daneben."""
    s = TX.same_opponent_gains()
    assert three(s["rank"]) == "0,24 / 0,32 / 0,49" and three(s["rank_anteil"], 0) == "8 / 11 / 14"
    assert TX._range(s["rank_gegner"], 1) == "2,9 bis 3,4"
    assert three(s["alone"], 1) == "16,2 / 20,7 / 26,8" and three(s["hit"], 1) == "6,4 / 10,5 / 14,3"
    assert three(TX.alone_against_rank_opponents(), 1) == "21,4 / 20,7 / 29,1"
    assert three(TX.core_numbers()["rank_anteil"], 1) == "0,3 / 10,6 / 6,6"
    assert "0,24 bis 0,49 Klassen weniger (8 bis 14 % der 2,9 bis 3,4 Klassen, die er prüft)" in TX.core_conditions()
    for text in (README, TX.measure_trap()):
        assert "0,24 / 0,32 / 0,49 Klassen weniger" in text and "8 / 11 / 14 %" in text
        assert "0,01 / 0,32 / 0,20 Klassen (0,3 / 10,6 / 6,6 %)" in text and "21,4 / 20,7 / 29,1 Punkte" in text
    assert "großen oder fast keinen Vorsprung" not in README + TX.measure_trap()
    assert "| geprüfte Klassen weniger, gegen „verschiedenste Tests“ | 0,24 | 0,32 | 0,49 |" in TX.measure_trap()


def test_smallest_cover_of_a_single_test_in_bauart_b():
    single = [r for r in ev.records("B") if r["regeln"]["kleinste"]["tests"] == 1]
    assert len(single) == 4 and all(r["regeln"]["kleinste"]["gruppe"] == r["klassen"] for r in single)
    assert "In Bauart B besteht die kleinste Überdeckung in 4 von 30 Programmen aus einem einzigen Test" in README


def test_group_sizes_and_selection_sizes():
    assert three(ev.rule_field(a, "kleinste", "gruppe") for a in ARTS) == "2,33 / 9,28 / 5,19"
    assert three(ev.rule_field(a, "kleinste", "tests") for a in ARTS) == "4,67 / 1,87 / 2,83"
    assert three((ev.class_range(a)[2] for a in ARTS), 1) == "18,4 / 19,6 / 22,2"
    assert three(ev.best_cover_summary(a)["gruppe_beste"] for a in ARTS) == "2,04 / 7,83 / 4,42"
    assert sum(ev.best_cover_summary(a)["bewiesen"] for a in ARTS) == 90
    assert three(ev.rule_field(a, "trennend", "tests") for a in ARTS) == "6,60 / 5,33 / 6,03"
    assert all(ev.rule_field(a, "trennend", "gruppe") == 1 for a in ARTS)


def test_at_q_zero_the_separating_selection_is_first_in_every_program():
    for art in ARTS:
        for role in ("abstimm", "mess", "frisch"):
            for r in ev.records(art, role):
                assert [ME.value_of(r, "trennend", 0.0, m) for m in L.MEASURES] == [1.0, 1.0, 1.0, 1.0]


def test_advantages_at_q03():
    rank = [ev.advantage(a, 0.3, "rank") for a in ARTS]
    assert three(a["vorsprung"] for a in rank) == "0,01 / 0,32 / 0,20"
    assert [(a["besser"], a["schlechter"]) for a in rank] == [(16, 14), (30, 0), (24, 6)]
    assert three((100 * ev.advantage(a, 0.3, "hit")["vorsprung"] for a in ARTS), 1) == "6,4 / 10,5 / 14,3"
    alone = [ev.advantage(a, 0.3, "alone") for a in ARTS]
    assert three((100 * a["vorsprung"] for a in alone), 1) == "16,2 / 20,7 / 26,8"
    assert all((a["besser"], a["besser_je_programm_bester"]) == (30, 30) for a in alone)
    assert three(a["vorsprung_je_programm_bester"] for a in rank) == "-0,03 / 0,30 / 0,09"
    assert three((100 * a["vorsprung_je_programm_bester"] for a in alone), 1) == "13,0 / 20,6 / 24,7"
    assert "−0,03 / 0,30 / 0,09" in README


def test_fresh_programs():
    assert three(ev.advantage(a, 0.3, "rank", "frisch")["vorsprung"] for a in ARTS) == "0,00 / 0,31 / 0,30"
    assert three((100 * ev.advantage(a, 0.3, "hit", "frisch")["vorsprung"] for a in ARTS), 1) == "5,6 / 10,4 / 15,9"
    assert three((100 * ev.advantage(a, 0.3, "alone", "frisch")["vorsprung"] for a in ARTS), 1) == "14,1 / 20,6 / 28,7"


def test_dependence_on_q():
    expected = {0.0: "0,25 / 0,34 / 0,50", 0.1: "0,15 / 0,34 / 0,44", 0.3: "0,01 / 0,32 / 0,20", 0.5: "-0,08 / 0,30 / 0,04"}
    for q, text in expected.items():
        assert three(ev.advantage(a, q, "rank")["vorsprung"] for a in ARTS) == text, q
    a = ev.advantage("A", 0.5, "rank")
    assert a["schlechter"] == 24 and "q = 0,5: −0,08 / 0,30 / 0,04" in README


def test_chosen_opponent_depends_on_the_measure():
    assert [ev.advantage(a, 0.3, "rank")["gegner"] for a in ARTS] == ["zweifach", "verschiedenste", "seltenste"]
    for measure in ("hit", "alone"):
        assert [ev.advantage(a, 0.3, measure)["gegner"] for a in ARTS] == ["verschiedenste"] * 3


def test_top_three_and_greedy():
    assert three((100 * ev.rule_mean(a, "trennend", 0.3, "top3") for a in ARTS), 1) == "82,3 / 78,9 / 79,1"
    best = [max(ev.rule_mean(a, n, 0.3, "top3") for n in ME.OPPONENTS) for a in ARTS]
    assert three((100 * v for v in best), 1) == "82,2 / 74,0 / 72,9"
    assert three(ev.rule_field(a, "gierig", "tests") for a in ARTS) == "7,08 / 6,28 / 7,20"
    assert three(ev.rule_mean(a, "gierig", 0.3, "rank") for a in ARTS) == "2,54 / 2,34 / 2,54"
    assert three(ev.rule_mean(a, "trennend", 0.3, "rank") for a in ARTS) == "2,69 / 2,73 / 2,88"


def test_spread_of_equally_small_separating_selections():
    spreads = [ev.separating_spread(a) for a in ARTS]
    assert [ev.fmt(s["rank_beste"]) for s in spreads] == ["2,60", "2,64", "2,79"]
    assert [ev.fmt(s["rank_schlechteste"]) for s in spreads] == ["2,76", "2,80", "3,02"]
    assert three(s["rank_schlechteste"] - s["rank_beste"] for s in spreads) == "0,16 / 0,16 / 0,23"
    assert [(ev.fmt(100 * s["alone_schlechteste"], 1), ev.fmt(100 * s["alone_beste"], 1)) for s in spreads] == [("55,9", "60,0"), ("40,7", "48,5"), ("47,5", "52,3")]
    assert [s["schlechteste_ueber_gegner"] for s in spreads] == [30, 29, 30]
    assert [s["bewiesen"] for s in spreads] == [299, 300, 300] and all(s["gerechnet"] == 300 for s in spreads)
    # die Spanne je Programm ist nicht die Spanne des mittleren Vorsprungs: dieser bleibt in jeder der 10 Nummern über null
    assert all(s["vorsprung_faelle"] == 10 and s["vorsprung_min"] > 0 for s in spreads)
    assert [(ev.fmt(s["vorsprung_min"]), ev.fmt(s["vorsprung_max"])) for s in spreads] == [("0,01", "0,03"), ("0,32", "0,35"), ("0,15", "0,23")]
    assert "in allen 10 Fällen zwischen 0,01 und 0,03 (A), 0,32 und 0,35 (B), 0,15 und 0,23 (C) Klassen" in README
    for art, s in zip(ARTS, spreads):
        assert f"zwischen {ev.fmt(s['vorsprung_min'])} und {ev.fmt(s['vorsprung_max'])} Klassen" in TX.ties_frozen(art)


def test_formula_chain_and_russel_rao():
    c = ev.chain_check()
    assert (c["kette_verletzt"], c["kette_vergleiche"]) == (0, 3_254_400)
    assert (c["rr_besser"], c["naish_besser"], c["faelle"]) == (28_046, 874_238, 1_084_800)
    assert "3.254.400" in README and "28.046 von 1.084.800" in README and "874.238" in README


def test_false_alarms():
    pool = [ev.alarm_summary(a, "vorrat", 0.02) for a in ARTS]
    assert three(s["naish2"][0] for s in pool) == "2,66 / 2,57 / 1,86" and three(s["ochiai"][0] for s in pool) == "1,02 / 1,00 / 1,01"
    assert sum(s["naish_schlechter"] for s in pool) == 90
    small = [ev.alarm_summary(a, "trennend", 0.10) for a in ARTS]
    assert three(s["naish2"][0] for s in small) == "3,73 / 3,83 / 4,08" and three(s["ochiai"][0] for s in small) == "3,64 / 3,80 / 4,07"
    assert [s["naish_schlechter"] for s in small] == [30, 18, 14]
    # „Mit Fehlalarmen kann sich die Reihenfolge umkehren“: ganzer Vorrat und 40 Zufallstests ja, kleinste trennende bei r = 0,02 nicht
    for a in ARTS:
        for suite in ("vorrat", "zufall40"):
            for rate in (0.02, 0.10):
                s = ev.alarm_summary(a, suite, rate)
                assert s["naish2"][0] > s["ochiai"][0], (a, suite, rate)
        few, many = ev.alarm_summary(a, "trennend", 0.02), ev.alarm_summary(a, "trennend", 0.10)
        assert few["naish2"][0] < few["ochiai"][0] and many["naish2"][0] > many["ochiai"][0]


PAIR_EXPECTED = {
    "verschiedenste": ([("0,24", "0,02"), ("0,32", "0,15"), ("0,49", "0,27")], [(21, 9), (22, 8), (29, 1)]),
    "seltenste": ([("0,03", "0,15"), ("0,81", "1,31"), ("0,20", "0,61")], [(28, 2), (30, 0), (29, 1)]),
    "zusaetzlich": ([("0,15", "0,17"), ("0,94", "1,41"), ("0,28", "0,69")], [(29, 1), (30, 0), (30, 0)]),
}


@pytest.mark.parametrize("opponent", list(PAIR_EXPECTED))
def test_two_faults_per_opponent(opponent):
    texts, counts = PAIR_EXPECTED[opponent]
    gains = TX.pair_gains(opponent)
    assert [(ev.fmt(gains[a][0]), ev.fmt(gains[a][1])) for a in ARTS] == texts
    two = [TX.pair_gain_programs(opponent, a)[1] for a in ARTS]
    assert [(sum(d > 1e-12 for d in t), sum(d < -1e-12 for d in t)) for t in two] == counts
    row = f"| {ME.RULE_NAMES[opponent]} | " + " | ".join(f"{a} → {b} ({c}/{d})" for (a, b), (c, d) in zip(texts, counts)) + " |"
    assert row in README and row in TX.pair_text()


def test_the_effect_of_two_faults_depends_on_the_opponent():
    assert all(two < one for one, two in TX.pair_gains("verschiedenste").values())
    for opponent in ("seltenste", "zusaetzlich"):
        assert all(two > one for one, two in TX.pair_gains(opponent).values())
    assert TX.strongest_with_two_faults() == ["verschiedenste"] * 3
    assert [ev.advantage(a, 0.3, "rank")["gegner"] for a in ARTS] == ["zweifach", "verschiedenste", "seltenste"]
    assert TX.pair_dependence() in README and TX.pair_dependence() in TX.pair_text()
    assert TX.pair_opponent_table() in README
    assert "zweifach" not in ME.PAIR_RULES and "zufall" not in ME.PAIR_RULES          # so steht es als „nicht gemessen“ im Text


def test_two_faults():
    assert "0,24 → 0,02 (A), 0,32 → 0,15 (B), 0,49 → 0,27 (C)" in README
    assert "0,03 → 0,15, 0,81 → 1,31, 0,20 → 0,61" in README
    assert ev.pct(ev.pair_summary("B", "verschiedenste", 0.3)["both_ahead"]) == "2,8 %" and ev.pct(ev.pair_summary("B", "trennend", 0.3)["both_ahead"]) == "2,1 %"
    assert three((100 * ev.pair_summary(a, "trennend", 0.0)["eindeutig"] for a in ARTS), 1) == "22,2 / 1,9 / 6,6"
    assert three((100 * ev.pair_summary(a, "vorrat", 0.0)["eindeutig"] for a in ARTS), 1) == "77,6 / 67,6 / 90,4"
    assert three((100 * ev.nested_share(a) for a in ARTS), 1) == "18,4 / 19,1 / 9,1"


def test_scenario_numbers_in_the_readme():
    p = PR.make_program("C", 8)
    sel = ev.selections_for(p)
    sep, opp, _ = ev.compare(p, sel.greedy, ME.opponent_suites(p, "verschiedenste", len(sel.greedy), sel.cover.tests), 0.3)
    assert (ev.pct(sep["alone"]), ev.pct(opp["alone"]), ev.fmt(sep["rank"]), ev.fmt(opp["rank"])) == ("59,3 %", "38,7 %", "2,50", "2,46")
    assert "teilt Platz 1 mit 17 Klassen gleicher Spalte" in README


def test_hand_example_numbers_in_the_readme():
    hand = hand_matrix()
    more_open = L.exact_measures(hand, suite("t1", "t6"), (0.3,))[0.3]
    fewer_open = L.exact_measures(hand, suite("t1", "t5"), (0.3,))[0.3]
    assert (ev.pct(more_open["alone"]), ev.pct(fewer_open["alone"])) == ("23,8 %", "14,0 %")
    assert (ev.fmt(more_open["rank"]), ev.fmt(fewer_open["rank"])) == ("2,10", "2,01")


def test_every_readme_line_with_alone_on_top_also_names_the_search_effort():
    for line in README.split("\n"):
        if re.search(r"allein (auf Platz 1|vorn)", line):
            assert re.search(r"gepr|Rang|Klasse", line), line[:120]


@pytest.mark.parametrize("name", ["core_message", "measure_trap", "pair_text"])
def test_app_texts_name_the_search_effort_next_to_alone(name):
    text = getattr(TX, name)()
    if re.search(r"allein auf Platz 1", text):
        assert re.search(r"gepr|prüfen", text)


def test_certain_failure_gap_of_the_chosen_opponents():
    assert TX.certain_gap().startswith("Bei sicher scheiternden Tests (q = 0) stand der Fehler mit „verschiedenste Tests“ nur in 43,7 bis 72,0 % der Fälle")
    assert "nur 1,34 bis 1,50 Klassen zu prüfen" in TX.certain_gap()
    assert "nur in 43,7 bis 72,0 % der Fälle allein auf Platz 1; zu prüfen waren im Mittel trotzdem nur 1,34 bis 1,50 Klassen" in README


def test_forbidden_sentences_do_not_appear():
    texts = [README] + [(ROOT / f).read_text(encoding="utf-8") for f in ("app.py", "tfs_texts.py", "tfs_constants.py", "tfs_evaluation.py")]
    for text in texts:
        for phrase in ("58 gegen 38", "Trennende Tests finden den Fehler", "ist die beste Formel", "stärkste Gegner sind die verschiedensten"):
            assert phrase not in text


def test_assumption_block_is_identical_in_app_and_readme():
    assert TX.ASSUMPTIONS_MARKDOWN in README
    assert "TX.ASSUMPTIONS_MARKDOWN" in (ROOT / "app.py").read_text(encoding="utf-8")


def test_readme_names_the_test_number_of_the_suite():
    import subprocess

    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests"], cwd=ROOT, capture_output=True,
                         text=True, stdin=subprocess.DEVNULL, timeout=600).stdout
    count = int(re.search(r"(\d+) tests? collected", out).group(1))
    assert f"– {count} Tests." in README
