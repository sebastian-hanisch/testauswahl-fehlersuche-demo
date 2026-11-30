"""Erzeugt tfs_tabellen.json (eingefrorene Messungen) fortsetzbar je Programm und rechnet Teile davon nach.

Aufruf:
  python tools/tfs_make_tables.py --cache ORDNER     # messen (höchstens --jobs Teilprozesse); fertige Programme liegen in ORDNER und werden nicht neu gerechnet
  python tools/tfs_make_tables.py --check            # je Bauart ein Programm: heuristische Auswahlen und alle Maße exakt nachrechnen,
                                                     # vom Löser gewählte Auswahlen auf Größe und Eigenschaft prüfen
  python tools/tfs_make_tables.py --presets          # Programme und Fehlerstellen der Beispielszenarien suchen
  python tools/tfs_make_tables.py --zeiten           # Rechenzeiten der Live-Rechnungen
"""

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import tfs_localize as L  # noqa: E402
import tfs_measure as ME  # noqa: E402
import tfs_programs as PR  # noqa: E402
import tfs_select as S  # noqa: E402
import tfs_solver as SO  # noqa: E402

TABLE = ROOT / "tfs_tabellen.json"
ROLES = {"abstimm": ME.TUNING, "mess": ME.MEASURED, "frisch": ME.FRESH}
CHECK_SEED = ME.MEASURED[0]


def rounded(value):
    """Gleitkommazahlen auf 12 Stellen runden (hält die Datei lesbar; Vergleiche beim Nachrechnen mit Toleranz 1e-9)."""
    if isinstance(value, float):
        return round(value, 12)
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v) for v in value]
    return value


def one_job(job):
    kind, art, seed, extra = job
    start = time.perf_counter()
    if kind == "basic":
        result = ME.measure_basic(art, seed)
    elif kind == "ties":
        result = ME.measure_ties(art, seed)
    elif kind == "alarm":
        result = ME.measure_alarms(art, seed, extra)
    else:
        result = ME.measure_pairs(art, seed, extra)
    return job[:3], rounded(result), time.perf_counter() - start


def run_jobs(jobs, cache: Path, processes: int) -> dict:
    cache.mkdir(parents=True, exist_ok=True)
    done, open_jobs = {}, []
    for job in jobs:
        path = cache / f"{job[0]}_{job[1]}_{job[2]}.json"
        if path.is_file():
            done[job[:3]] = json.loads(path.read_text(encoding="utf-8"))
        else:
            open_jobs.append(job)
    start = time.time()
    if open_jobs:
        with ProcessPoolExecutor(max_workers=processes) as pool:
            futures = [pool.submit(one_job, job) for job in open_jobs]
            for number, future in enumerate(as_completed(futures), 1):
                key, result, seconds = future.result()
                (cache / f"{key[0]}_{key[1]}_{key[2]}.json").write_text(json.dumps(result), encoding="utf-8")
                done[key] = result
                if number % 20 == 0 or number == len(open_jobs):
                    print(f"  {key[0]}: {number}/{len(open_jobs)} fertig ({time.time() - start:.0f} s)", flush=True)
    return done


def preset_separating() -> dict:
    """Kleinste trennende Auswahlen der Programme aus den Beispielszenarien, vorgerechnet (die Live-Rechnung dauert)."""
    import tfs_constants as C

    result = {}
    for preset in C.PRESETS.values():
        art, seed = preset["art"], preset["program"]
        key = f"{art}{seed}"
        if key in result:
            continue
        choice = SO.smallest_separating(PR.make_program(art, seed).matrix, ME.NODE_LIMIT)
        result[key] = {"tests": list(choice.tests), "bewiesen": choice.proven}
    return result


def build(cache: Path, processes: int) -> dict:
    basic_jobs = [("basic", art, seed, None) for art in PR.ARTS for role in ROLES for seed in ROLES[role]]
    print("Grundmessung (B1, B1b)", flush=True)
    basic = run_jobs(basic_jobs, cache, processes)
    suites = {(art, seed): {name: rule["auswahlen"] for name, rule in basic[("basic", art, seed)]["regeln"].items()}
              for art in PR.ARTS for seed in ME.MEASURED}
    print("Gleichstände (B2, B3)", flush=True)
    ties = run_jobs([("ties", art, seed, None) for art in PR.ARTS for seed in ME.MEASURED], cache, processes)
    print("Fehlalarme (B5)", flush=True)
    alarms = run_jobs([("alarm", art, seed, suites[(art, seed)]) for art in PR.ARTS for seed in ME.MEASURED], cache, processes)
    print("zwei Fehler (B6)", flush=True)
    pairs = run_jobs([("pairs", art, seed, suites[(art, seed)]) for art in PR.ARTS for seed in ME.MEASURED], cache, processes)
    return {
        "meta": {"erzeugt_mit": "tools/tfs_make_tables.py", "knotenbudget": ME.NODE_LIMIT, "varianten": ME.VARIANTS, "q": list(ME.QS),
                 "masse": list(L.MEASURES), "alarm_ziehungen": ME.ALARM_DRAWS, "paar_grenze": ME.PAIR_LIMIT, "vorrat_ziehungen_zwei": ME.PAIR_DRAWS},
        "programme": {art: {role: [basic[("basic", art, seed)] for seed in ROLES[role]] for role in ROLES} for art in PR.ARTS},
        "gleichstand": {art: [ties[("ties", art, seed)] for seed in ME.MEASURED] for art in PR.ARTS},
        "alarm": {art: [alarms[("alarm", art, seed)] for seed in ME.MEASURED] for art in PR.ARTS},
        "paare": {art: [pairs[("pairs", art, seed)] for seed in ME.MEASURED] for art in PR.ARTS},
        "presets": preset_separating(),
    }


def write(table: dict) -> None:
    TABLE.write_text(json.dumps(table, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def close(a, b) -> bool:
    return abs(a - b) <= 1e-9


def check_program(table: dict, art: str, seed: int) -> list[str]:
    """Rechnet ein Messprogramm nach; Rückgabe: Liste der Abweichungen."""
    record = next(r for r in table["programme"][art]["mess"] if r["seed"] == seed)
    program = PR.make_program(art, seed)
    m = program.matrix
    errors = []
    if program.classes != record["klassen"]:
        return [f"{art}{seed}: Klassenzahl"]
    rules = record["regeln"]
    cover = tuple(rules["kleinste"]["auswahlen"][0])
    separating = tuple(rules["trennend"]["auswahlen"][0])
    fresh_cover, fresh_sep = SO.smallest_cover(m, ME.NODE_LIMIT), SO.smallest_separating(m, ME.NODE_LIMIT)
    if not (S.covers(m, cover) and len(cover) == len(fresh_cover.tests)):
        errors.append(f"{art}{seed}: kleinste Überdeckung (Größe oder Eigenschaft)")
    if not (S.separates(m, separating) and len(separating) == len(fresh_sep.tests)):
        errors.append(f"{art}{seed}: kleinste trennende (Größe oder Eigenschaft)")
    size = len(separating)
    expected = {"verschiedenste": ME.opponent_suites(program, "verschiedenste", size, cover),
                "zusaetzlich": ME.opponent_suites(program, "zusaetzlich", size, cover),
                "zufall": ME.opponent_suites(program, "zufall", size, cover),
                "seltenste": ME.opponent_suites(program, "seltenste", size, cover),
                "gierig": [ME.greedy_suite(program, v) for v in range(ME.VARIANTS)]}
    for name, suites in expected.items():
        if [sorted(s) for s in suites] != rules[name]["auswahlen"]:
            errors.append(f"{art}{seed}: Auswahlen der Regel {name}")
    double = rules["zweifach"]["auswahlen"][0]
    if not (S.covers(m, double) and len(double) == size):
        errors.append(f"{art}{seed}: zweifach (Größe oder Eigenschaft)")
    for name, rule in rules.items():
        values = L.mean_measures(m, rule["auswahlen"], ME.QS)
        for q in ME.QS:
            if not all(close(values[q][x], stored) for x, stored in zip(L.MEASURES, rule["werte"][str(q)])):
                errors.append(f"{art}{seed}: Maße der Regel {name}, q = {q}")
    return errors


def check() -> int:
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    errors = []
    for art in PR.ARTS:
        found = check_program(table, art, CHECK_SEED)
        print(f"Bauart {art}, Programm {CHECK_SEED}: {'gleich' if not found else found}")
        errors += found
    for key, entry in table["presets"].items():
        art, seed = key[0], int(key[1:])
        m = PR.make_program(art, seed).matrix
        if not S.separates(m, entry["tests"]):
            errors.append(f"Beispielszenario {key}: Auswahl trennt nicht")
    print(f"--check: {len(errors)} Abweichungen")
    return 1 if errors else 0


def search_presets() -> None:
    from tfs_evaluation import search_scenarios

    search_scenarios(print)


def timings() -> None:
    from tfs_evaluation import timing_report

    timing_report(print)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--presets", action="store_true")
    parser.add_argument("--zeiten", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.check:
        return check()
    if args.presets:
        search_presets()
        return 0
    if args.zeiten:
        timings()
        return 0
    if not args.cache:
        parser.error("--cache ORDNER angeben (Zwischenstände je Programm)")
    write(build(Path(args.cache), min(4, args.jobs)))
    print(f"geschrieben: {TABLE.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
