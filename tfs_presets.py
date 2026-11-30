"""Permalink (Begrenzen), Presets und Zufalls-Seed-Buttons (Standardmuster aus dem Demo-Portfolio)."""

import random
from dataclasses import dataclass

import streamlit as st

import tfs_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    choices: tuple | None = None


SETTING_SPECS = {
    "art_radio": SettingSpec("art", str, C.DEFAULT_ART, choices=("A", "B", "C")),
    "program_input": SettingSpec("prog", int, C.DEFAULT_PROGRAM, 0, C.PROGRAM_MAX),
    "suite_select": SettingSpec("auswahl", str, C.DEFAULT_SUITE, choices=C.SUITES),
    "fault_select": SettingSpec("fehler", int, 1, 1, C.FAULT_MAX),
    "q_slider": SettingSpec("q", float, C.DEFAULT_Q, C.Q_MIN, C.Q_MAX),
    "oseed_input": SettingSpec("lauf", int, C.DEFAULT_OUTCOME_SEED, 0, C.OUTCOME_SEED_MAX),
    # Regler bei den Experimenten (nicht in der Seitenleiste)
    "opponent_radio": SettingSpec("gegner", str, C.LIVE_OPPONENTS[0], choices=C.LIVE_OPPONENTS),
    "alarm_slider": SettingSpec("alarm", float, 0.0, 0.0, max(C.ALARM_RATES), choices=C.ALARM_RATES),
    "e4_suite_radio": SettingSpec("formeln", str, C.E4_DEFAULT_SUITE, choices=C.E4_SUITES),
    "fault2_select": SettingSpec("fehler2", int, C.DEFAULT_FAULT2, 1, C.FAULT_MAX),
    "e5_suite_radio": SettingSpec("zwei", str, "e1", choices=("e1", "vorrat")),
}
EXPERIMENT_KEYS = ("opponent_radio", "alarm_slider", "e4_suite_radio", "fault2_select", "e5_suite_radio")
PRESET_KEYS = {"art": "art_radio", "program": "program_input", "suite": "suite_select", "fault": "fault_select", "q": "q_slider", "oseed": "oseed_input",
               "opponent": "opponent_radio", "alarm": "alarm_slider", "e4suite": "e4_suite_radio", "fault2": "fault2_select", "e5suite": "e5_suite_radio"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def parse_value(spec: SettingSpec, raw):
    """Wert aus der Adresszeile: umwandeln, auf die Grenzen begrenzen, nur erlaubte Wahlwerte; sonst None."""
    try:
        value = spec.caster(raw)
    except (ValueError, TypeError):
        return None
    if spec.choices is not None:
        if value not in spec.choices:
            return None
        return value
    if spec.caster is float and value != value:
        return None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    if spec.url_param == "q":
        value = round(round(value / C.Q_STEP) * C.Q_STEP, 2)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            value = parse_value(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def gueltige_klasse(value, classes: int) -> bool:
    """Ob ein Wert aus einem Auswahlfeld eine Klasse 1 bis K ist. Streamlit gibt die Beschriftung als Text zurück,
    wenn der Browser eine Option schickt, die es nach einem Programmwechsel nicht mehr gibt."""
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= classes


def clamp_faults(classes: int) -> None:
    """Vor den Auswahlfeldern: Fehlerklassen innerhalb von 1 bis K halten und die zweite von der ersten verschieden."""
    fault = st.session_state.get("fault_select", 1)
    if not gueltige_klasse(fault, classes):
        fault = 1
        st.session_state["fault_select"] = fault
    second = st.session_state.get("fault2_select", C.DEFAULT_FAULT2)
    if not gueltige_klasse(second, classes) or second == fault:
        st.session_state["fault2_select"] = fault % classes + 1


def apply_preset(name):
    for key, state_key in PRESET_KEYS.items():
        if key in C.PRESETS[name]:
            st.session_state[state_key] = C.PRESETS[name][key]


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None (zustandslos)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden (jedes ist nach seinem Merkmal ausgesucht):")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_program():
    st.session_state["program_input"] = random.randint(0, C.PROGRAM_MAX)


def randomize_outcomes():
    st.session_state["oseed_input"] = random.randint(0, C.OUTCOME_SEED_MAX)
