"""Verdikte an von Hand gesetzten Werten: jeder Zweig, jede Schwelle, jede Zahl. Kein Verdikt nennt „allein auf Platz 1“ ohne die geprüften Klassen."""

import numpy as np

import tfs_evaluation as ev


def view(greater=0, equal=1, any_failed=True, executed=True, same=0, rank=1.0, ranks=None):
    return ev.FaultView(np.array([True]), {}, greater, equal, any_failed, executed, same, rank, ranks or {"naish2": rank, "ochiai": rank})


def values(rank, alone, hit=0.5):
    return {"rank": rank, "alone": alone, "hit": hit, "top3": 0.9}


def pair(failed=(True,), others=(), child=None, parent=None):
    return ev.PairView(np.array(failed), tuple(others), child, parent)


def test_numbers_use_german_decimals():
    assert ev.fmt(2.5) == "2,50" and ev.pct(0.1234) == "12,3 %" and ev.klass(0) == "K1"
    assert ev.klassen_wort(1) == "1 Klasse" and ev.klassen_wort(3) == "3 Klassen"


def test_single_alone_on_top():
    kind, text = ev.verdict_single(view(), 20)
    assert kind == "success" and "allein auf Platz 1" in text and "**1 Klasse** zu prüfen" in text


def test_single_shared_top_with_equal_columns():
    kind, text = ev.verdict_single(view(equal=4, same=3, rank=2.5), 20)
    assert kind == "warning" and "**teilt Platz 1** mit 3 Klassen" in text and "Davon haben 3 dieselbe Spalte" in text
    assert "Kein Ausgang dieser Tests kann sie trennen" in text and "bei diesem Ausgang gleichauf" not in text and "**2,5 Klassen**" in text
    text = ev.verdict_single(view(equal=4, same=1, rank=2.5), 20)[1]
    assert "Die übrigen sind bei diesem Ausgang gleichauf; ein anderer Ausgang kann sie trennen" in text
    text = ev.verdict_single(view(equal=2, same=0, rank=1.5), 20)[1]
    assert "Keine davon hat dieselbe Spalte" in text and "mit 1 Klasse" in text


def test_single_lower_rank():
    kind, text = ev.verdict_single(view(greater=2, equal=1, rank=3.0), 12)
    assert kind == "warning" and "**auf Platz 3**." in text and "(von 12" in text
    assert "gleichauf mit 2 Klassen" in ev.verdict_single(view(greater=2, equal=3, rank=4.0), 12)[1]


def test_single_without_failure_and_unexecuted():
    kind, text = ev.verdict_single(view(any_failed=False, rank=10.5), 20)
    assert kind == "info" and text.startswith("Kein Test ist gescheitert: Ochiai stellt dann alle Klassen gleich.") and "10,5" in text
    kind, text = ev.verdict_single(view(executed=False, any_failed=False, rank=10.5), 20)
    assert kind == "warning" and "Kein Test dieser Auswahl führt die Fehlerklasse aus: Ochiai kann sie dann nicht nach vorn bringen." in text
    assert "sagen nichts" not in text and "sagen über sie nichts" not in text


def test_without_a_failed_test_ochiai_ties_all_classes_but_naish2_does_not():
    """Warum der Verdikt-Text Ochiai nennt und nicht „die Verdachtsformeln“: Ohne gescheiterten Test ordnet Naish2 noch nach den bestandenen."""
    import tfs_localize as L

    cov = np.array([[1, 1, 0], [1, 0, 0], [1, 0, 1]], dtype=bool)
    counts = L.counters(cov, np.zeros(3, dtype=bool))
    assert len(set(L.ochiai(*counts).tolist())) == 1
    assert len(set(L.naish2(*counts).tolist())) > 1


def test_compare_always_names_both_counts():
    for sep, opp in ((values(1.5, 0.6), values(2.5, 0.2)), (values(2.5, 0.6), values(1.5, 0.2)), (values(2.0, 0.6), values(2.01, 0.2))):
        text = ev.verdict_compare(sep, opp, "„Gegner“", 6, 0.3, False)[1]
        assert "Bis zum Fehler" in text and "Allein auf Platz 1: 60,0 % gegen 20,0 %" in text and "Trefferchance" in text and "6 Tests" in text


def test_compare_branches_and_threshold():
    kind, text = ev.verdict_compare(values(2.00, 0.6), values(2.049, 0.2), "G", 5, 0.3, False)
    assert kind == "info" and "praktisch gleich viel Suche" in text and "40 Punkte auseinanderliegt" in text
    kind, text = ev.verdict_compare(values(2.00, 0.6), values(2.06, 0.2), "G", 5, 0.3, False)
    assert kind == "success" and "**0,06 Klassen weniger**" in text
    kind, text = ev.verdict_compare(values(2.06, 0.6), values(2.00, 0.2), "G", 5, 0.3, False)
    assert kind == "warning" and "trennenden Auswahl mehr prüfen" in text


def test_compare_at_q_zero():
    text = ev.verdict_compare(values(1.0, 1.0, 1.0), values(1.2, 0.7), "G", 5, 0.0, False)[1]
    assert "per Konstruktion" in text and "nach Bauart" not in text and "1 Klasse zu prüfen" in text
    kind, text = ev.verdict_compare(values(1.0, 1.0, 1.0), values(1.0, 1.0, 1.0), "G", 5, 0.0, True)
    assert kind == "info" and "gibt es keinen Unterschied" in text


def test_covers_verdicts():
    kind, text = ev.verdict_covers(2, [3.0, 3.0, 3.0], None)
    assert kind == "info" and "Alle geprüften gleich kleinen Auswahlen haben hier dieselbe Gruppengröße" in text and "gleich gut" not in text
    assert "noch nicht gerechnet" in text
    kind, text = ev.verdict_covers(4, [3.5, 2.0, 4.0], True)
    assert kind == "warning" and "**2,00 statt 4,00**" in text and "Wahl des Lösers: 3,50" in text and "nicht" not in text.split("Löser")[1]
    assert "nicht bewiesen" in ev.verdict_covers(4, [3.5, 2.0], False)[1]


def test_formula_verdicts():
    kind, text = ev.verdict_formula(0.0, view(), False)
    assert kind == "success" and "bewiesen" in text and "Rang" in text and "genau ein Fehler" in text and "mindestens ein Test scheitert" in text
    assert "scheitert kein Test" in ev.verdict_formula(0.0, view(any_failed=False), False)[1]
    kind, text = ev.verdict_formula(0.02, view(ranks={"naish2": 3.0, "ochiai": 1.0}), True)
    assert kind == "warning" and "Der Satz gilt nicht mehr" in text and "**3,0**" in text and "**1,0**" in text
    kind, text = ev.verdict_formula(0.02, view(ranks={"naish2": 2.0, "ochiai": 2.0}), False)
    assert kind == "info" and "Beide gleich" in text and "kein Fehlalarm aufgetreten" in text
    assert ev.verdict_formula(0.1, view(ranks={"naish2": 1.0, "ochiai": 2.0}), True)[0] == "info"


def test_two_fault_verdicts():
    kind, text = ev.verdict_two(pair(child=2, parent=0), 0, 2)
    assert kind == "warning" and "**Verschachtelt:**" in text and "K3 ausführt, führt auch K1" in text and "sicher scheiternden Tests" in text
    assert ev.verdict_two(pair(failed=(False, False)), 0, 1)[1].startswith("Kein Test scheitert")
    kind, text = ev.verdict_two(pair(others=[(4,), (6,), (1, 2)]), 0, 1)
    assert kind == "warning" and "Einzelfehler K5" in text and "1 weitere mit gleicher Spalte" in text
    assert "Dasselbe Muster hat 1 andere Fehlermenge" in ev.verdict_two(pair(others=[(1, 2)]), 0, 3)[1]
    assert "Dasselbe Muster haben 2 andere Fehlermengen" in ev.verdict_two(pair(others=[(1, 2), (2, 4)]), 0, 3)[1]
    kind, text = ev.verdict_two(pair(), 0, 1)
    assert kind == "success" and "eindeutig" in text
