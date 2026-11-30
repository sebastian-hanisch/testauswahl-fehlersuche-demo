"""Auswahlfelder mit Schlüssel: Beschriftungen hängen nicht vom Programm ab, und ungültige Werte werden abgefangen.

Hintergrund: Streamlit gibt die vom Browser geschickte Beschriftung als Text zurück, wenn sie zu keiner Option
passt. AppTest bildet diesen Weg nicht nach; geprüft werden deshalb die beiden Vorkehrungen."""
from streamlit.testing.v1 import AppTest

from tfs_presets import gueltige_klasse


def test_gueltige_klasse():
    assert gueltige_klasse(1, 5) and gueltige_klasse(5, 5)
    for falsch in (0, 6, -1, "K3", "3", None, True, 2.0):
        assert not gueltige_klasse(falsch, 5), falsch


def _optionen(seed):
    at = AppTest.from_file("../app.py", default_timeout=120)
    at.session_state["program_input"] = seed
    at.run()
    assert not at.exception
    return list(at.selectbox(key="fault_select").options), list(at.selectbox(key="fault2_select").options)


def test_beschriftung_haengt_nicht_vom_programm_ab():
    for optionen in (_optionen(0), _optionen(177)):
        for liste in optionen:
            assert all(o.startswith("K") and o[1:].isdigit() for o in liste), liste
