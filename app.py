"""Abdecken ist nicht Unterscheiden - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Fehlersuche aus der Testabdeckung: Welche Tests wählt man, und was verraten ihre Ergebnisse über die fehlerhafte Codestelle?

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import numpy as np
import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import tfs_constants as C
import tfs_evaluation as ev
import tfs_faults as FA
import tfs_localize as L
import tfs_measure as ME
import tfs_programs as PR
import tfs_select as S
import tfs_solver as SO
import tfs_texts as TX
from tfs_layout import dunkles_design, kopf_css
from tfs_pdf_export import make_pdf, report_lines
from tfs_presets import (
    clamp_faults,
    gueltige_klasse,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_outcomes,
    randomize_program,
    sidebar_presets,
    sync_query_params,
)
from tfs_visualization import build_formulas, build_matrix, build_measures, build_ranking

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Abdecken ist nicht Unterscheiden – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False, max_entries=32)
def _program(art, seed):
    return PR.make_program(art, seed)


@st.cache_data(show_spinner=False, max_entries=32)
def _selections(art, seed):
    return ev.selections_for(_program(art, seed))


@st.cache_data(show_spinner=False, max_entries=64)
def _compare(art, seed, separating, opponent, q):
    program = _program(art, seed)
    sel = _selections(art, seed)
    suites = ME.opponent_suites(program, opponent, len(separating), sel.cover.tests)
    return ev.compare(program, list(separating), suites, q)


@st.cache_data(show_spinner=False, max_entries=16)
def _cover_stats(art, seed):
    program = _program(art, seed)
    sel = _selections(art, seed)
    variants = ev.cover_variants(program)
    suites = [tuple(sel.cover.tests)] + [v for v in dict.fromkeys(variants) if v != tuple(sel.cover.tests)]
    return [(s, ev.cover_stats(program, s)) for s in suites]


@st.cache_data(show_spinner=False, max_entries=16)
def _best_cover(art, seed):
    program = _program(art, seed)
    sel = _selections(art, seed)
    choice = SO.best_separating_cover(program.matrix, len(sel.cover.tests), C.NODE_LIMIT_BEST_COVER_APP)
    return choice, None if choice.tests is None else ev.cover_stats(program, choice.tests)


@st.cache_data(show_spinner=False, max_entries=16)
def _smallest_separating(art, seed):
    return SO.smallest_separating(_program(art, seed).matrix, C.NODE_LIMIT_APP)


@st.cache_data(show_spinner=False, max_entries=24)
def _formula_means(art, seed, suite, q, rate):
    return ev.program_formula_ranks(_program(art, seed), list(suite), q, rate)


# --- Einleitung und Seitenleiste -------------------------------------------------------------------------------------------------------------

st.html(kopf_css(dunkles_design()))
load_permalink_settings()
init_session_state_defaults()

with st.container(key="kopf"):
    st.title("🔎 Abdecken ist nicht Unterscheiden")
    st.markdown(f"**Bauart {PR.ART_NAMES[st.session_state['art_radio']]}** · Programm {int(st.session_state['program_input'])}")
st.markdown(TX.INTRO)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/fehler-einkreisen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
In einem Programm ist eine Stelle kaputt, und Sie sehen nur, welche Testläufe scheitern. Wer jede Stelle mindestens einmal ausführt, weiß damit noch nicht unbedingt, welche es ist: Stellen, die genau dieselben Testläufe durchlaufen, sehen in jedem Ergebnis gleich aus. Verlangt man, dass jedes Paar von Stellen durch einen Testlauf **getrennt** wird, verschwinden solche Gruppen. Stellen, die kein Testfall des Vorrats trennt, zählt die Demo als eine **Klasse**. Ob man den Fehler dann schneller findet, hängt davon ab, was man zählt. Die Demo rechnet an erfundenen Programmen und sagt nichts über echte Software.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/fehler-einkreisen-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Fehlersuche", expanded=True):
    st.markdown(TX.HOW_IT_WORKS)
    st.markdown(TX.METHOD_TABLE)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Programm**")
    art = st.radio("Bauart", PR.ARTS, format_func=PR.ART_NAMES.get, key="art_radio")
    program_seed = int(st.number_input("Programm-Seed", 0, C.PROGRAM_MAX, key="program_input", step=1, help="Legt das erfundene Programm und seinen Vorrat von 300 Tests fest."))
    st.button("🎲 Neues Programm würfeln", width="stretch", on_click=randomize_program)
    program = _program(art, program_seed)
    clamp_faults(program.classes)
    st.markdown("**Auswahl und Fehler**")
    suite_name = st.selectbox("Testauswahl", C.SUITES, format_func=C.SUITE_NAMES.get, key="suite_select")
    st.caption(C.SUITE_HELP[suite_name])
    # Die Beschriftung darf nicht vom Programm abhängen: Sonst passt nach einem Programmwechsel die vom Browser
    # geschickte Beschriftung zu keiner Option mehr, und das Feld liefert Text statt einer Zahl.
    chosen = st.selectbox("Fehlerhafte Klasse", list(range(1, program.classes + 1)), key="fault_select", format_func=lambda k: f"K{k}")
    fault = (chosen if gueltige_klasse(chosen, program.classes) else 1) - 1
    st.caption(f"K{fault + 1} umfasst die Codestellen {', '.join(str(i + 1) for i in program.members[fault])}.")
    q = st.slider("q: ein ausführender Test besteht trotzdem", C.Q_MIN, C.Q_MAX, step=C.Q_STEP, key="q_slider",
                  help="Mit dieser Wahrscheinlichkeit besteht ein Test, obwohl er die fehlerhafte Klasse ausführt. Gilt für die Experimente 1, 2 und 4.")
    oseed = int(st.number_input("Zufalls-Seed der Ausgänge", 0, C.OUTCOME_SEED_MAX, key="oseed_input", step=1,
                                help="Legt fest, welche Tests in diesem Lauf trotz Fehler bestehen. Derselbe Test geht in jeder Auswahl gleich aus."))
    st.button("🎲 Neue Ausgänge würfeln", width="stretch", on_click=randomize_outcomes)

q = round(float(q), 2)
with st.spinner("Baue Programm und Auswahlen …"):
    sel = _selections(art, program_seed)
world = ev.make_world(art, program_seed, oseed)
classes = program.classes

# kleinste trennende: vorgerechnet (Beispielszenarien), schon gerechnet oder auf Knopfdruck
separating = ev.frozen_separating(art, program_seed)
separating_source = "vorgerechnet" if separating is not None else None
if separating is None and st.session_state.get("sep_key") == (art, program_seed):
    separating, separating_source = _smallest_separating(art, program_seed), "gerechnet"

# --- Experiment 1 ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Experiment 1: Ein Fehler, eine Auswahl")
fallback = False
if suite_name == C.SUITE_SMALLEST:
    if separating is None:
        st.info("Die kleinste trennende Auswahl wird erst auf Knopfdruck gerechnet. Bis dahin zeigt die Seite die **gierig trennende** Auswahl.")
        if st.button("Kleinste trennende rechnen", key="sep_button"):
            st.session_state["sep_key"] = (art, program_seed)
            with st.spinner(f"HiGHS sucht mit höchstens {C.NODE_LIMIT_APP} Knoten (hier {TX.SEPARATING_TIME}, in der Cloud länger) …"):
                _smallest_separating(art, program_seed)
            st.rerun()
        fallback = True
    elif separating.tests is None:
        st.warning("Im Knotenbudget wurde keine trennende Auswahl gefunden. Die Seite zeigt die gierig trennende.")
        fallback = True
if suite_name == C.SUITE_SMALLEST and not fallback:
    suite = tuple(separating.tests)
    proof = "bewiesen kleinste" if separating.proven else "beste im Knotenbudget gefundene, nicht bewiesen kleinste"
    st.caption(f"{separating_source.capitalize()}: {proof} trennende Auswahl.")
elif suite_name == C.SUITE_COVER:
    suite = tuple(sel.cover.tests)
elif suite_name == C.SUITE_DIVERSE:
    suite = sel.diverse
else:
    suite = sel.greedy
shown_suite = C.SUITE_GREEDY if fallback else suite_name
if suite_name == C.SUITE_COVER:
    st.caption("HiGHS (relative Lücke 0): " + ("bewiesen kleinste Überdeckung." if sel.cover.proven else "nicht bewiesen."))

cov = program.matrix[list(suite)]
groups = L.column_groups(cov)
failed, _ = ev.run_outcomes(program.matrix, suite, fault, q, 0.0, world)
view = ev.look(program.matrix, suite, fault, failed)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Klassen K", classes)
m2.metric("Tests in der Auswahl", len(suite), help=f"Zum Trennen aller K Klassen braucht jede Auswahl mindestens {S.lower_bound_separating(classes)} Tests (aufgerundeter Logarithmus zur Basis 2 von K + 1).")
m3.metric("Untere Schranke zum Trennen", S.lower_bound_separating(classes))
m4.metric("Größte Gruppe gleicher Spalte", f"{max(len(g) for g in groups)} Klassen", help="Klassen mit gleicher Spalte kann kein Ausgang dieser Tests trennen.")
st.plotly_chart(build_matrix(cov, suite, failed, fault), width="stretch", key="matrix_chart")
st.caption("Zeilen: Tests der Auswahl mit Ausgang in diesem Lauf; Spalten: Klassen. Die fehlerhafte Klasse ist rot hinterlegt. In der Zeile „Gruppe“ haben "
           "Klassen mit demselben Buchstaben in dieser Auswahl dieselbe Spalte.")
values = L.ochiai_value(*L.counters(cov, failed)[:3])
st.plotly_chart(build_ranking(view.scores["ochiai"], values, fault), width="stretch", key="ranking_chart")
expected = L.exact_fault_measures(cov, fault, (q,))[q]
st.markdown(f"**Über alle Ausgänge gemittelt** (diese Auswahl, diese Fehlerklasse, q = {ev.fmt(q)}, exakt gerechnet): **{ev.fmt(expected['rank'])}** geprüfte Klassen "
            f"bis zum Fehler, Trefferchance {ev.pct(expected['hit'])}, allein auf Platz 1 in {ev.pct(expected['alone'])}.")

single_kind, single_text = ev.verdict_single(view, classes)
pdf_key = (art, program_seed, shown_suite, fault, q, oseed)
if st.button("📄 PDF erstellen", key="pdf_button"):
    st.session_state["pdf"] = (pdf_key, make_pdf(report_lines(program, shown_suite, suite, fault, q, oseed, view, single_text)))
if st.session_state.get("pdf", (None, None))[0] == pdf_key:
    st.download_button("⬇️ PDF herunterladen", st.session_state["pdf"][1], file_name="fehlersuche.pdf", mime="application/pdf", key="pdf_download")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Läuft jede Stelle, findet man dann den Fehler?")
getattr(st, single_kind)(single_text)
st.markdown(TX.core_message())
st.caption(TX.core_conditions())

st.markdown("---")

# --- Experiment 2 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Gleich viele Tests, anders gewählt")
if suite_name == C.SUITE_SMALLEST and not fallback:
    compare_suite, compare_name = tuple(separating.tests), "kleinste trennende" if separating.proven else "trennende (nicht bewiesen kleinste)"
else:
    compare_suite, compare_name = sel.greedy, "gierig trennende"
opponent = st.radio("Gegner mit gleich vielen Tests", C.LIVE_OPPONENTS, format_func=lambda o: ME.RULE_NAMES[o], key="opponent_radio", horizontal=True)
st.caption(f"Live für dieses Programm: {compare_name} Auswahl ({len(compare_suite)} Tests) gegen „{ME.RULE_NAMES[opponent]}“ mit genauso vielen Tests "
           f"(gewürfelte Gleichstände: Mittel über {ME.VARIANTS} Auswahlen). Exakt über alle Ausgänge, jede Klasse einmal als Fehler; q = {ev.fmt(q)}.")
with st.spinner("Rechne alle Ausgänge durch …"):
    sep_values, opp_values, opp_separates = _compare(art, program_seed, tuple(compare_suite), opponent, q)
c1, c2, c3 = st.columns(3)
for column, name, scale, digits in ((c1, "rank", 1, 2), (c2, "hit", 100, 1), (c3, "alone", 100, 1)):
    unit = "" if name == "rank" else " %"
    column.metric(C.MEASURE_NAMES[name], f"{ev.fmt(scale * sep_values[name], digits)}{unit}",
                  delta=f"{ev.fmt(scale * (sep_values[name] - opp_values[name]), digits)}{unit if name == 'rank' else ' Punkte'} gegen den Gegner",
                  delta_color="inverse" if name == "rank" else "normal")
st.caption(f"Groß: die trennende Auswahl; darunter der Abstand zum Gegner. {C.ALONE_WARNING}")
kind, text = ev.verdict_compare(sep_values, opp_values, f"„{ME.RULE_NAMES[opponent]}“", len(compare_suite), q, opp_separates)
getattr(st, kind)(text)

st.markdown("#### Das Maß belohnt die Bauart")
st.markdown(TX.measure_trap())
frozen_rows, opponent_names = {}, {}
for measure in ("rank", "hit", "alone"):
    pairs = [ev.advantage(art, qq, measure) for qq in ME.QS]
    frozen_rows[measure] = [(a["trennend"], a["gegner_wert"]) for a in pairs]
    opponent_names[measure] = [ME.RULE_NAMES[a["gegner"]] for a in pairs]
st.plotly_chart(build_measures(frozen_rows, ME.QS, opponent_names), width="stretch", key="measures_chart")
st.caption(f"Eingefroren für Bauart {art}: Programme 0 bis 29, Gegner je Maß und q auf den Programmen 100 bis 129 gewählt.")
col_q, col_set = st.columns(2)
frozen_q = col_q.radio("q der eingefrorenen Tabellen", ME.QS, index=2, format_func=lambda v: ev.fmt(v, 1), key="frozen_q", horizontal=True)
frozen_role = col_set.radio("Programme", ("mess", "frisch"), format_func={"mess": "0 bis 29", "frisch": "frische 200 bis 229"}.get, key="frozen_role", horizontal=True)
st.markdown(TX.advantage_table(frozen_q, frozen_role))
st.markdown(f"**Alle fünf Gegner, Bauart {art}** (q = {ev.fmt(frozen_q, 1)}, Mittel über 30 Programme):")
st.markdown(TX.rule_table(art, frozen_q, frozen_role))
st.caption(TX.GROUP_NOTE)

st.markdown("---")

# --- Experiment 3 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Welche kleinste?")
st.caption("Es kann mehrere gleich kleine Überdeckungen geben. Live: die Wahl des Lösers und weitere aus 10 vertauschten Spaltenreihenfolgen; die am besten trennende "
           "gleich kleine (Zielgröße: möglichst viele getrennte Paare) auf Knopfdruck.")
stats = _cover_stats(art, program_seed)
best_key = st.session_state.get("best_key") == (art, program_seed)
if not best_key and st.button("Am besten trennende gleich kleine rechnen", key="best_button"):
    st.session_state["best_key"] = (art, program_seed)
    best_key = True
rows = [(("Wahl des Lösers" if i == 0 else f"weitere {i}"), s, v) for i, (s, v) in enumerate(stats)]
best_proven = None
if best_key:
    with st.spinner(f"HiGHS rechnet mit höchstens {C.NODE_LIMIT_BEST_COVER_APP} Knoten (hier {TX.SEPARATING_TIME}, in der Cloud länger) …"):
        best_choice, best_values = _best_cover(art, program_seed)
    if best_values is None:
        st.warning("Im Knotenbudget wurde keine solche Auswahl gefunden.")
    else:
        rows.append(("am besten trennend", best_choice.tests, best_values))
        best_proven = best_choice.proven
st.markdown(TX.cover_table(rows))
st.caption(TX.GROUP_NOTE)
kind, text = ev.verdict_covers(len(sel.cover.tests), [v["gruppe"] for _, _, v in rows], best_proven)
getattr(st, kind)(text)
st.markdown(TX.ties_frozen(art))

st.markdown("---")

# --- Experiment 4 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Welche Formel?")
col_r, col_s = st.columns(2)
rate = col_r.select_slider("r: ein Test ohne Fehler scheitert trotzdem (Fehlalarm)", options=list(C.ALARM_RATES), format_func=lambda v: ev.fmt(v, 2), key="alarm_slider")
e4_name = col_s.radio("Auswahl", C.E4_SUITES, format_func=C.E4_SUITE_NAMES.get, key="e4_suite_radio", horizontal=True)
rate = float(rate)
e4_tests = tuple(ev.e4_suite(program, e4_name, sel.greedy))
e4_failed, e4_alarms = ev.run_outcomes(program.matrix, e4_tests, fault, q, rate, world)
e4_view = ev.look(program.matrix, e4_tests, fault, e4_failed)
with st.spinner("Ziehe Ausgänge für alle Klassen …"):
    e4_means = _formula_means(art, program_seed, e4_tests, q, rate)
st.plotly_chart(build_formulas(e4_view.ranks, e4_means, classes), width="stretch", key="formula_chart")
st.caption(f"Geprüfte Klassen bis zum Fehler (Klasse {ev.klass(fault)}), kleiner ist besser. Blau: dieser Lauf ({int(e4_failed.sum())} gescheiterte Tests, davon "
           f"{int(e4_alarms.sum())} Fehlalarme). Grau: Mittel über alle {classes} Klassen als Fehlerstelle, je Klasse {C.E4_DRAWS} gezogene Ausgänge, q = {ev.fmt(q)}.")
kind, text = ev.verdict_formula(rate, e4_view, bool(e4_alarms.any()))
getattr(st, kind)(text)
st.markdown(TX.alarm_table(art))
st.markdown(TX.chain_note())

st.markdown("---")

# --- Experiment 5 ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Zwei Fehler")
st.caption("Jetzt sind zwei Klassen fehlerhaft, und Tests scheitern sicher (q = 0): Ein Test scheitert genau dann, wenn er mindestens eine der beiden ausführt.")
col_a, col_b = st.columns(2)
chosen2 = col_a.selectbox("Zweite fehlerhafte Klasse", [k for k in range(1, classes + 1) if k != fault + 1], key="fault2_select", format_func=lambda k: f"K{k}")
fault2 = (chosen2 if gueltige_klasse(chosen2, classes) and chosen2 != fault + 1 else (fault + 1) % classes + 1) - 1
e5_choice = col_b.radio("Auswahl für zwei Fehler", ("e1", "vorrat"), format_func={"e1": "wie in Experiment 1", "vorrat": "ganzer Vorrat (300 Tests)"}.get,
                        key="e5_suite_radio", horizontal=True)
e5_tests = tuple(range(PR.POOL)) if e5_choice == "vorrat" else tuple(suite)
pair = ev.pair_view(program.matrix, e5_tests, fault, fault2)
cov5 = program.matrix[list(e5_tests)]
if len(e5_tests) <= 30:
    st.plotly_chart(build_matrix(cov5, e5_tests, pair.failed, fault, fault2), width="stretch", key="pair_matrix_chart")
else:
    st.caption(f"{len(e5_tests)} Tests, davon scheitern {int(pair.failed.sum())}; die Matrix wird erst bei höchstens 30 Tests gezeichnet.")
ef, ep, f, p = L.counters(cov5, pair.failed)
st.plotly_chart(build_ranking(L.ochiai(ef, ep, f, p), L.ochiai_value(ef, ep, f), fault, fault2), width="stretch", key="pair_ranking_chart")
kind, text = ev.verdict_two(pair, fault, fault2)
getattr(st, kind)(text)
if pair.others:
    listed = "; ".join(" und ".join(ev.klass(c) for c in s) for s in pair.others[:12])
    more = f" … ({len(pair.others)} insgesamt)" if len(pair.others) > 12 else ""
    st.markdown(f"**Andere Fehlermengen mit demselben Muster:** {listed}{more}")
st.markdown("#### Die trennende Auswahl ist für genau einen Fehler gebaut")
st.markdown(TX.pair_text())
st.markdown(TX.pair_table())

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(TX.LIMITS_MARKDOWN)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(TX.ASSUMPTIONS_MARKDOWN)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/fehler-einkreisen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist, welcher Test welche Klasse ausführt, und die Ergebnisse der ausgewählten Tests. Gesucht sind eine Testauswahl und eine Rangfolge der Klassen nach Verdacht, mit denen man die fehlerhafte Klasse bald findet.

| Symbol | Bedeutung |
|---|---|
| $K$ | Zahl der Klassen |
| $a_{tc}$ | 1, wenn Test $t$ die Klasse $c$ ausführt |
| $x_t$ | 1, wenn Test $t$ ausgewählt ist |
| $F$, $P$ | Zahl der gescheiterten und der bestandenen Tests |
| $e_f$, $e_p$ | gescheiterte und bestandene Tests, die die Klasse ausführen |
| $q$ | Wahrscheinlichkeit, dass ein Test mit dem Fehler trotzdem besteht |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/fehler-einkreisen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(TX.MATH_INTRO)
    st.markdown(TX.MATH_MARKDOWN)

sync_query_params({"art_radio": art, "program_input": program_seed, "suite_select": suite_name, "fault_select": fault + 1, "q_slider": q, "oseed_input": oseed,
                   "opponent_radio": opponent, "alarm_slider": rate, "e4_suite_radio": e4_name, "fault2_select": fault2 + 1, "e5_suite_radio": e5_choice})

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
