"""Oberfläche: Eckfälle, jede Auswahl, Knopfrechnungen, die Regler der Experimente, PDF, Permalink und die Zellen der Matrix."""

from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import tfs_constants as C
import tfs_evaluation as ev
import tfs_pdf_export as PDF
import tfs_presets as P
import tfs_programs as PR
import tfs_visualization as V

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(**state):
    at = AppTest.from_file(APP, default_timeout=300)
    for key, value in state.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texts(at):
    return [e.value for kind in (at.success, at.info, at.warning, at.error) for e in kind]


@pytest.mark.parametrize("art,program", [("A", 999), ("B", 999), ("C", 999), ("B", 0), ("C", 1)])
def test_corner_programs_with_every_selection(art, program):
    at = _app(art_radio=art, program_input=program)
    classes = PR.make_program(art, program).classes
    for suite in ("kleinste", "verschiedenste", "gierig", "trennend"):
        at.selectbox(key="suite_select").set_value(suite).run()
        assert not at.exception, (suite, [str(e) for e in at.exception])
    at.selectbox(key="fault_select").set_value(classes).run()
    assert not at.exception


@pytest.mark.parametrize("q", [C.Q_MIN, C.Q_MAX])
def test_q_edges_and_outcome_seed_edges(q):
    at = _app(q_slider=q, oseed_input=C.OUTCOME_SEED_MAX)
    at.selectbox(key="suite_select").set_value("kleinste").run()
    assert not at.exception


def test_smallest_separating_button():
    at = _app(art_radio="A", program_input=5)
    at.selectbox(key="suite_select").set_value("trennend").run()
    assert any("erst auf Knopfdruck" in text for text in _texts(at))
    at.button(key="sep_button").click().run()
    assert not at.exception
    assert any("Gerechnet:" in c.value and "trennende Auswahl" in c.value for c in at.caption)
    assert not any("erst auf Knopfdruck" in text for text in _texts(at))


def test_preset_programs_have_a_precomputed_smallest_separating_selection():
    at = _app(suite_select="trennend")
    assert any(c.value.startswith("Vorgerechnet: bewiesen kleinste trennende") for c in at.caption)
    assert not any(b.key == "sep_button" for b in at.button)


def test_best_cover_button_changes_the_verdict_text():
    at = _app(art_radio="B", program_input=0)
    assert any("noch nicht gerechnet" in text for text in _texts(at))
    at.button(key="best_button").click().run()
    assert not at.exception
    assert not any("noch nicht gerechnet" in text for text in _texts(at))
    assert any("am besten trennend" in m.value for m in at.markdown)


@pytest.mark.parametrize("rate", list(C.ALARM_RATES))
def test_every_alarm_rate_and_formula_suite(rate):
    at = _app(alarm_slider=rate)
    for suite in C.E4_SUITES:
        at.radio(key="e4_suite_radio").set_value(suite).run()
        assert not at.exception, (rate, suite)


def test_experiment_two_and_five_controls():
    at = _app()
    at.radio(key="opponent_radio").set_value("seltenste").run()
    for value in (0.0, 0.5):
        at.radio(key="frozen_q").set_value(value).run()
        for role in ("mess", "frisch"):
            at.radio(key="frozen_role").set_value(role).run()
            assert not at.exception
    classes = PR.make_program("A", 0).classes
    for second in (2, classes):
        at.selectbox(key="fault2_select").set_value(second).run()
        for suite in ("e1", "vorrat"):
            at.radio(key="e5_suite_radio").set_value(suite).run()
            assert not at.exception


def test_second_fault_never_equals_the_first():
    at = _app(fault_select=2, fault2_select=2)
    assert at.selectbox(key="fault2_select").value != 2
    at.selectbox(key="fault_select").set_value(3).run()
    assert at.selectbox(key="fault2_select").value != 3


def test_fault_is_reset_when_the_new_program_has_fewer_classes():
    big = max(range(20), key=lambda s: PR.make_program("A", s).classes)
    small = min(range(20), key=lambda s: PR.make_program("A", s).classes)
    at = _app(program_input=big)
    at.selectbox(key="fault_select").set_value(PR.make_program("A", big).classes).run()
    at.number_input(key="program_input").set_value(small).run()
    assert not at.exception and at.selectbox(key="fault_select").value <= PR.make_program("A", small).classes


def test_pdf_button():
    at = _app()
    at.button(key="pdf_button").click().run()
    assert not at.exception and at.get("download_button")


def test_pdf_text_is_latin1():
    program = PR.make_program("A", 0)
    sel = ev.selections_for(program)
    failed, _ = ev.run_outcomes(program.matrix, sel.greedy, 0, 0.3, 0.0, ev.make_world("A", 0, 0))
    view = ev.look(program.matrix, sel.greedy, 0, failed)
    lines = PDF.report_lines(program, "gierig", sel.greedy, 0, 0.3, 0, view, ev.verdict_single(view, program.classes)[1])
    assert PDF.make_pdf(lines).startswith(b"%PDF")
    assert PDF.latin1("✗ „a“ – ≥") == 'x "a" - >='


def test_permalink_round_trip_and_invalid_values_are_ignored():
    at = AppTest.from_file(APP, default_timeout=300)
    for key, value in {"art": "C", "prog": "12", "auswahl": "verschiedenste", "fehler": "99", "q": "0.9", "lauf": "-5", "gegner": "unsinn", "alarm": "0.05"}.items():
        at.query_params[key] = value
    at.run()
    assert not at.exception
    assert at.radio(key="art_radio").value == "C" and at.number_input(key="program_input").value == 12
    assert at.selectbox(key="suite_select").value == "verschiedenste" and at.slider(key="q_slider").value == pytest.approx(C.Q_MAX)
    assert at.number_input(key="oseed_input").value == 0 and at.radio(key="opponent_radio").value == "verschiedenste"
    assert at.select_slider(key="alarm_slider").value == pytest.approx(0.05)


def test_parse_value_rounds_q_to_the_step():
    assert P.parse_value(P.SETTING_SPECS["q_slider"], "0.33") == pytest.approx(0.35)
    assert P.parse_value(P.SETTING_SPECS["q_slider"], "nan") is None
    assert P.parse_value(P.SETTING_SPECS["alarm_slider"], "0.03") is None


def test_matrix_cells_show_fault_columns_and_groups():
    cov = np.array([[1, 1, 0, 1], [0, 0, 1, 0]], dtype=bool)
    labels, codes, texts, _ = V.matrix_cells(cov, (5, 9), np.array([True, False]), 1, 2)
    assert labels == ["Gruppe", "t5 ✗ gescheitert", "t9 ✓ bestanden"]
    assert codes[0] == [7, 7, 6, 7] and texts[0] == ["a", "a", "", "a"]          # K1, K2, K4 haben dieselbe Spalte
    assert codes[1] == [1, 2, 5, 1] and codes[2] == [0, 3, 4, 0]


def test_ranking_figure_always_contains_the_fault_classes():
    scores = np.linspace(1, 0, 30)
    fig = V.build_ranking(scores, scores, 29, 28, show=5)
    assert {"K30", "K29"} <= set(fig.data[0].x) and len(fig.data[0].x) == 7
