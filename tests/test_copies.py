"""Kopien: Der Zufallsgenerator und das Nachladen stimmen mit ihren Quellen überein (übersprungen, wenn die Quelle nicht neben dem Repo liegt)."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def test_rng_matches_the_template():
    source = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
    if not source.is_file():
        pytest.skip("Vorlage liegt nicht neben dem Repo")
    copy = _lines(ROOT / "tfs_rng.py")
    assert copy[0].startswith("# Kopie von sebastianhanisch-website/tools/templates/rng_splitmix64_exact.py")
    assert copy[1:] == _lines(source)


@pytest.mark.parametrize("name", ["modul_frisch.py", "tests/test_modul_frisch.py"])
def test_reload_helper_matches_its_source(name):
    source = ROOT.parent / "taktik-muster-demo" / name
    if not source.is_file():
        pytest.skip("Quelle liegt nicht neben dem Repo")
    original = _lines(source)
    assert _lines(ROOT / name)[:len(original)] == original            # in der Testdatei steht dahinter ein eigener Test zum Aufbau von app.py
    if name == "modul_frisch.py":
        assert len(_lines(ROOT / name)) == len(original)
