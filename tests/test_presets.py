"""Beispielszenarien: vollständig, gültig, jedes zeigt sein Merkmal mit der erwarteten Verdikt-Zeile, jedes ist nach diesem Merkmal gesucht."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import tfs_constants as C
import tfs_evaluation as ev
import tfs_faults as FA
import tfs_measure as ME
import tfs_presets as P
import tfs_programs as PR

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_presets_are_complete_and_valid():
    assert len(C.PRESETS) == 6 and set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            assert P.parse_value(spec, preset[key]) == pytest.approx(preset[key]) if spec.caster is float else P.parse_value(spec, preset[key]) == preset[key], (name, key)
        classes = PR.make_program(preset["art"], preset["program"]).classes
        assert 1 <= preset["fault"] <= classes and 1 <= preset["fault2"] <= classes and preset["fault"] != preset["fault2"]


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS.values()))
    for key, state_key in P.PRESET_KEYS.items():
        assert first[key] == P.SETTING_SPECS[state_key].default, key


def test_the_scenario_search_finds_exactly_these_settings():
    found = ev.search_scenarios(lambda *_: None)
    p = C.PRESETS
    assert (found["start"]["program"], found["start"]["fault"], found["start"]["oseed"]) == (0, p["Trennend, ein Fehler"]["fault"], 0)
    assert (found["abgedeckt"]["program"], found["abgedeckt"]["fault"]) == (p["Alles abgedeckt, wenig eingegrenzt"]["program"], 1)
    assert found["gleich"]["program"] == p["Gleich viele, anders gewählt"]["program"]
    assert (found["alarm"]["program"], found["alarm"]["fault"], found["alarm"]["oseed"]) == (0, 1, p["Fehlalarm kippt die Formel"]["oseed"])
    two = p["Zwei Fehler wie einer"]
    assert (found["zwei"]["program"], found["zwei"]["fault"], found["zwei"]["fault2"]) == (two["program"], two["fault"], two["fault2"])
    nested = p["Verschachtelte Fehler"]
    assert (found["verschachtelt"]["fault2"], found["verschachtelt"]["fault"]) == (nested["fault"], nested["fault2"])      # (Eltern, Kind)


def _setup(name):
    preset = C.PRESETS[name]
    program = PR.make_program(preset["art"], preset["program"])
    sel = ev.selections_for(program)
    suite = tuple(sel.cover.tests) if preset["suite"] == "kleinste" else sel.greedy
    failed, _ = ev.run_outcomes(program.matrix, suite, preset["fault"] - 1, preset["q"], 0.0, ev.make_world(preset["art"], preset["program"], preset["oseed"]))
    view = ev.look(program.matrix, suite, preset["fault"] - 1, failed)
    return preset, program, sel, suite, view


def test_start_scenario_shows_the_fault_alone_on_top():
    preset, program, sel, suite, view = _setup("Trennend, ein Fehler")
    kind, text = ev.verdict_single(view, program.classes)
    assert kind == "success" and "allein auf Platz 1" in text and "1 Klasse" in text


def test_covered_but_not_narrowed_down():
    preset, program, sel, suite, view = _setup("Alles abgedeckt, wenig eingegrenzt")
    assert len(suite) == 2 and view.same_column >= 7 and view.equal == view.same_column + 1
    assert view.same_column == 17 and view.equal == 18 < program.classes             # wenig, nicht nichts: 6 Klassen sind ausgeschlossen
    assert program.classes - view.equal == 6
    kind, text = ev.verdict_single(view, program.classes)
    assert kind == "warning" and "Kein Ausgang dieser Tests kann sie trennen" in text


def test_same_number_chosen_differently():
    preset, program, sel, suite, view = _setup("Gleich viele, anders gewählt")
    suites = ME.opponent_suites(program, preset["opponent"], len(suite), sel.cover.tests)
    sep, opp, separates = ev.compare(program, suite, suites, preset["q"])
    assert abs(sep["rank"] - opp["rank"]) < ev.SAME_RANK and sep["alone"] - opp["alone"] >= 0.20
    kind, text = ev.verdict_compare(sep, opp, f"„{ME.RULE_NAMES[preset['opponent']]}“", len(suite), preset["q"], separates)
    assert kind == "info" and "praktisch gleich viel Suche" in text
    assert "Nach diesem Merkmal ausgewählt" in C.PRESET_HELP["Gleich viele, anders gewählt"]


def test_false_alarm_flips_the_formula():
    preset, program, sel, _, _ = _setup("Fehlalarm kippt die Formel")
    pool = ev.e4_suite(program, preset["e4suite"], sel.greedy)
    failed, alarms = ev.run_outcomes(program.matrix, pool, preset["fault"] - 1, preset["q"], preset["alarm"], ev.make_world("A", preset["program"], preset["oseed"]))
    view = ev.look(program.matrix, pool, preset["fault"] - 1, failed)
    assert alarms.any() and view.ranks["ochiai"] == 1 < view.ranks["naish2"]
    kind, text = ev.verdict_formula(preset["alarm"], view, True)
    assert kind == "warning" and "Der Satz gilt nicht mehr" in text


def test_two_faults_look_like_a_third_single_fault():
    preset, program, sel, suite, _ = _setup("Zwei Fehler wie einer")
    a, b = preset["fault"] - 1, preset["fault2"] - 1
    view = ev.pair_view(program.matrix, suite, a, b)
    singles = [s[0] for s in view.others if len(s) == 1]
    assert view.nested_child is None and singles and a not in singles and b not in singles
    kind, text = ev.verdict_two(view, a, b)
    assert kind == "warning" and "Einzelfehler" in text


def test_nested_faults_are_never_separable():
    preset, program, sel, _, _ = _setup("Verschachtelte Fehler")
    a, b = preset["fault"] - 1, preset["fault2"] - 1
    view = ev.pair_view(program.matrix, range(PR.POOL), a, b)
    assert view.nested_child is not None and FA.nested(program.matrix, view.nested_child, view.nested_parent)
    assert ev.verdict_two(view, a, b)[1].startswith("**Verschachtelt:**")


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_each_preset_renders_its_verdicts_in_the_app(name):
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    preset, program, sel, suite, view = _setup(name)
    shown = [e.value for kind in (at.success, at.info, at.warning, at.error) for e in kind]
    assert ev.verdict_single(view, program.classes)[1] in shown
    a, b = preset["fault"] - 1, preset["fault2"] - 1
    e5 = range(PR.POOL) if preset["e5suite"] == "vorrat" else suite
    assert ev.verdict_two(ev.pair_view(program.matrix, e5, a, b), a, b)[1] in shown
