"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben.

Die Matrix Test × Klasse wird in allen Ansichten gleich gezeichnet: Klassen in fester Reihenfolge K1, K2, …, eine Zeile je Test der Auswahl, darüber die
Gruppen mit gleicher Spalte."""

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import tfs_constants as C
import tfs_localize as L


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.2), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


# Farbcodes: 0 nicht ausgeführt, 1 ausgeführt, 2 Fehlerspalte ausgeführt, 3 Fehlerspalte leer, 4 zweiter Fehler ausgeführt, 5 zweite Spalte leer,
# 6 Klasse mit eigener Spalte (Gruppenzeile), 7 ff. Gruppen
_BASE_CODES = (C.COLOR_EMPTY, C.COLOR_EXECUTED, C.COLOR_FAULT, "#f6cfcf", C.COLOR_SECOND_FAULT, "#fbe3c5", "#ffffff")
_CODES = _BASE_CODES + C.GROUP_COLORS
_SCALE = [[stop / len(_CODES), color] for i, color in enumerate(_CODES) for stop in (i, i + 1)]


def class_label(index: int) -> str:
    return f"K{index + 1}"


def matrix_cells(cov: np.ndarray, tests, failed, fault: int, second: int | None = None):
    """Zeilennamen, Farbcodes, Zellentexte (Gruppenbuchstaben) und Hovertexte der Matrix (rein, damit der Test die Zellen prüfen kann)."""
    classes = cov.shape[1]
    groups = [g for g in L.column_groups(cov) if len(g) > 1]
    group_of = {c: i for i, g in enumerate(groups) for c in g}
    header_codes = [7 + group_of[c] % len(C.GROUP_COLORS) if c in group_of else 6 for c in range(classes)]
    header_text = [chr(ord("a") + group_of[c] % 26) if c in group_of else "" for c in range(classes)]
    header_hover = [f"{class_label(c)}: gleiche Spalte wie {', '.join(class_label(o) for o in groups[group_of[c]] if o != c)}" if c in group_of
                    else f"{class_label(c)}: eigene Spalte" for c in range(classes)]
    labels, codes, texts, hovers = ["Gruppe"], [header_codes], [header_text], [header_hover]
    for row, test in enumerate(tests):
        mark = "✗ gescheitert" if failed[row] else "✓ bestanden"
        labels.append(f"t{test} {mark}" if failed is not None else f"t{test}")
        line, hover = [], []
        for c in range(classes):
            ran = bool(cov[row, c])
            if c == fault:
                code = 2 if ran else 3
            elif second is not None and c == second:
                code = 4 if ran else 5
            else:
                code = 1 if ran else 0
            line.append(code)
            hover.append(f"t{test} führt {class_label(c)} {'aus' if ran else 'nicht aus'}")
        codes.append(line)
        texts.append([""] * classes)
        hovers.append(hover)
    return labels, codes, texts, hovers


def build_matrix(cov: np.ndarray, tests, failed, fault: int, second: int | None = None):
    labels, codes, texts, hovers = matrix_cells(cov, tests, failed, fault, second)
    xs = [class_label(c) for c in range(cov.shape[1])]
    fig = go.Figure(go.Heatmap(z=codes, x=xs, y=labels, text=texts, texttemplate="%{text}", textfont=dict(size=11, color="#000000"),
                               customdata=hovers, hovertemplate="%{customdata}<extra></extra>", colorscale=_SCALE, zmin=-0.5, zmax=len(_CODES) - 0.5,
                               showscale=False, xgap=2, ygap=2))
    fig.update_yaxes(autorange="reversed", type="category", tickfont=dict(size=11))
    fig.update_xaxes(type="category", tickfont=dict(size=9), side="top")
    return _base(fig, height=90 + 26 * len(labels))


def build_ranking(scores_ochiai, values, fault: int, second: int | None = None, show: int = 15):
    """Balken des Ochiai-Werts je Klasse, höchster zuerst; die Fehlerklasse(n) farbig, auch wenn sie nicht unter den ersten `show` ist."""
    order = sorted(range(len(values)), key=lambda c: (-scores_ochiai[c], c))
    shown = order[:show]
    for f in (fault, second):
        if f is not None and f not in shown:
            shown = shown + [f]
    colors = [C.COLOR_FAULT if c == fault else (C.COLOR_SECOND_FAULT if c == second else "#9a9a9a") for c in shown]
    fig = go.Figure(go.Bar(x=[class_label(c) for c in shown], y=[float(values[c]) for c in shown], marker_color=colors,
                           hovertemplate="%{x}: Ochiai %{y:.3f}<extra></extra>"))
    fig.update_yaxes(title_text="Verdacht (Ochiai)", range=[0, 1.05])
    fig.update_xaxes(type="category")
    return _base(fig, height=300)


def build_measures(rows: dict, qs, opponent_names: dict):
    """Eingefroren: je Maß die trennende Auswahl und der je Maß gewählte Gegner über q. rows[maß] = Liste je q von (trennend, Gegner)."""
    titles = ("geprüfte Klassen bis zum Fehler", "Trefferchance (%)", "allein auf Platz 1 (%)")
    fig = make_subplots(rows=1, cols=3, subplot_titles=titles)
    xs = [str(q).replace(".", ",") for q in qs]
    for column, measure in enumerate(("rank", "hit", "alone"), 1):
        scale = 1 if measure == "rank" else 100
        separating = [scale * pair[0] for pair in rows[measure]]
        opponent = [scale * pair[1] for pair in rows[measure]]
        fig.add_trace(go.Scatter(x=xs, y=separating, mode="lines+markers", line=dict(color="#2F6B65", width=3), name="trennend", showlegend=column == 1,
                                 hovertemplate="q = %{x}: %{y:.2f}<extra>trennend</extra>"), row=1, col=column)
        fig.add_trace(go.Scatter(x=xs, y=opponent, mode="lines+markers", line=dict(color="#d95f02", width=3, dash="dot"), name="gewählter Gegner (je Maß)",
                                 showlegend=column == 1, customdata=[opponent_names[measure][i] for i in range(len(xs))],
                                 hovertemplate="q = %{x}: %{y:.2f}<extra>%{customdata}</extra>"), row=1, col=column)
        fig.update_yaxes(rangemode="tozero", row=1, col=column)
        fig.update_xaxes(title_text="q", type="category", row=1, col=column)
    fig = _base(fig, height=340)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.3, yanchor="top"))
    return fig


def build_formulas(this_run: dict, average: dict, classes: int):
    names = [L.FORMULA_NAMES[f] for f in L.FORMULAS]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=names, y=[this_run[f] for f in L.FORMULAS], name="dieser Lauf", marker_color="#4c78a8", hovertemplate="%{x}: %{y:.2f}<extra>dieser Lauf</extra>"))
    fig.add_trace(go.Bar(x=names, y=[average[f] for f in L.FORMULAS], name="alle Klassen, Mittel aus Ziehungen", marker_color="#b0b0b0",
                         hovertemplate="%{x}: %{y:.2f}<extra>Mittel</extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text=f"geprüfte Klassen (von {classes})", rangemode="tozero")
    return _base(fig, height=320)
