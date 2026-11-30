"""PDF-Bericht eines Laufs (fpdf2 mit Kernschrift: nur Zeichen aus Latin-1)."""

from fpdf import FPDF

import tfs_constants as C
import tfs_evaluation as ev
import tfs_programs as PR

_REPLACE = {"–": "-", "—": "-", "−": "-", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "…": "...", "≥": ">=", "≤": "<=", "→": "->", "✗": "x",
            "✓": "ok", "**": ""}


def latin1(text: str) -> str:
    """Zeichen ersetzen, die die Kernschriften nicht kennen, und Markdown-Sterne entfernen."""
    for old, new in _REPLACE.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def report_lines(program: PR.Program, suite_name: str, suite, fault: int, q: float, outcome_seed: int, view: ev.FaultView, verdict_text: str) -> list[str]:
    lines = [
        f"Programm: Bauart {PR.ART_NAMES[program.art]}, Programm-Seed {program.seed}, {program.classes} Klassen, Vorrat {PR.POOL} Tests.",
        f"Auswahl: {C.SUITE_NAMES.get(suite_name, suite_name)}, {len(suite)} Tests: {', '.join(f't{t}' for t in suite)}.",
        f"Fehler in Klasse {ev.klass(fault)} (Codestellen {', '.join(str(i + 1) for i in program.members[fault])}).",
        f"Wahrscheinlichkeit, dass ein ausführender Test trotzdem besteht: q = {ev.fmt(q)}; Zufalls-Seed der Ausgänge {outcome_seed}.",
        f"Gescheiterte Tests: {', '.join(f't{t}' for t, f in zip(suite, view.failed) if f) or 'keine'}.",
        f"Verdikt: {verdict_text}",
    ]
    return lines


def make_pdf(lines: list[str]) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, latin1("Abdecken ist nicht Unterscheiden - ein Lauf"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=10)
    for line in lines:
        pdf.multi_cell(0, 6, latin1(line), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(0, 5, latin1("Erfundene Programme, genau ein Fehler: Über echte Programme oder Testsuiten sagt das nichts."), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
