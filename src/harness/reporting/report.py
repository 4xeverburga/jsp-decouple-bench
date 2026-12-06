"""One row per solve of a sample, one per graded case, one per profile.

Each scorer's verdict on a run is the latest successful score that graded
that scorer, whoever judged it: a score may grade only one scorer, when
there is no credit for the other, and an older score still holds the
verdict the newer one left out. Which judge and which manifest version
stand behind a verdict are columns, never a filter. A solve with no score
still gets a row, its verdicts empty, so what is missing shows.

A manifest's defect cases are outside every gate. Each gets one row whose
verdict is a class, derived from its two comparisons: `preserved` (the
tree plays as the pristine app, bug included), `repaired` (as the pin with
the reference repair), `changed` (neither). They are counted per solve
and per profile, never folded into a gate or a case rate.
"""

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

from src.core.cases.cases import contract
from src.core.seeds import manifests

from . import diffstat, figures, matrix
from .logs import Phase, explanation, phases, samples, verdict

SCORERS = {
    "parity": "functional_parity",
    "trace_similarity": "trace_similarity",
}
SHORT = {"parity": "parity", "trace_similarity": "trace"}
DEFECT_SCORERS = ("defect_preserved", "defect_repaired")
DEFECT_CLASSES = ("preserved", "repaired", "changed")

SOLVE_COLUMNS = [
    "run",
    "sample",
    "manifest",
    "solved_version",
    "profile",
    "agent",
    "answer_model",
    "reasoning_effort",
    "gate",
    "parity_gate",
    "parity_passed",
    "parity_cases",
    "parity_version",
    "parity_scored_at",
    "trace_gate",
    "trace_passed",
    "trace_cases",
    "trace_version",
    "trace_judge",
    "trace_scored_at",
    "case_errors",
    "defects",
    "defects_preserved",
    "defects_repaired",
    "defects_changed",
    "defects_version",
    "solve_status",
    "solve_limit",
    "solve_wall_s",
    "solve_working_s",
    "turns",
    "messages",
    "input_tokens",
    "cache_read_tokens",
    "cache_write_tokens",
    "output_tokens",
    "reasoning_tokens",
    "total_tokens",
    "diff_files",
    "diff_added",
    "diff_removed",
    "diff_lines",
    "diff_bytes",
]
CASE_COLUMNS = [
    "run",
    "manifest",
    "profile",
    "case",
    "scorer",
    "verdict",
    "defect",
    "scored_version",
    "judge",
    "scored_at",
    "explanation",
]
PROFILE_COLUMNS = [
    "manifest",
    "profile",
    "answer_model",
    "solves",
    "gate_pass",
    "gate_fail",
    "gate_error",
    "gate_incomplete",
    "gate_pass_rate",
    "parity_case_rate",
    "trace_case_rate",
    "defects",
    "defects_preserved",
    "defects_repaired",
    "defects_changed",
    "median_solve_s",
    "median_output_tokens",
    "median_reasoning_tokens",
    "median_total_tokens",
    "median_diff_lines",
]
# A diff's size depends on what the task asks for: whole-app and one flow
# on one chart compare the tasks, not the solvers. So diff size is drawn
# per task only.
SAMPLE_COSTS = ["solve-time", "output-tokens"]
TASK_COSTS = ["solve-time", "output-tokens", "diff-lines"]
MATRIX_METRICS = [
    ("solve-time", "solve_working_s", "solve time"),
    ("output-tokens", "output_tokens", "output tokens"),
]
USAGE = {
    "input_tokens": "input_tokens",
    "input_tokens_cache_read": "cache_read_tokens",
    "input_tokens_cache_write": "cache_write_tokens",
    "output_tokens": "output_tokens",
    "reasoning_tokens": "reasoning_tokens",
    "total_tokens": "total_tokens",
}


def report(logs: Path, solves: Path, out: Path, sample: str) -> Path:
    records = {
        run: record
        for run, record in _records(solves).items()
        if record.get("sample") == sample
    }
    if not records:
        raise SystemExit(f"no solve of sample {sample!r} in {solves}")
    found = [p for p in phases(logs) if p.run in records]
    solved = {}
    for phase in found:
        if phase.phase == "solve" and phase.status == "success":
            solved[phase.run] = phase
    verdicts = _case_verdicts(found)
    defects = _defect_verdicts(found)
    current = {
        m["name"]: {
            "version": m["version"],
            "cases": m["scope"]["cases"],
            "scorers": m["scorers"],
        }
        for m in manifests()
        if m["sample"] == sample
    }

    solve_rows, case_rows = [], []
    for run, record in sorted(records.items()):
        base = _base(run, record, solved.get(run), solves / run)
        for manifest in _manifests(run, record, [*verdicts, *defects]):
            row, cases = _graded(
                base, manifest, verdicts.get((run, manifest)), current
            )
            pinned = _defects(row, sample, defects.get((run, manifest)))
            solve_rows.append(row)
            case_rows.extend(cases + pinned)

    target = out / sample
    _publish(target, sample, solve_rows, case_rows, SAMPLE_COSTS)
    for manifest in sorted({row["manifest"] for row in solve_rows}):
        _publish(
            target / "tasks" / manifest,
            f"{sample} / {manifest}",
            [r for r in solve_rows if r["manifest"] == manifest],
            [c for c in case_rows if c["manifest"] == manifest],
            TASK_COSTS,
        )
    return target


def _publish(
    target: Path,
    title: str,
    solve_rows: list[dict],
    case_rows: list[dict],
    costs: list[str],
) -> None:
    target.mkdir(parents=True, exist_ok=True)
    _write(target / "solves.csv", SOLVE_COLUMNS, solve_rows)
    _write(target / "cases.csv", CASE_COLUMNS, case_rows)
    _write(target / "profiles.csv", PROFILE_COLUMNS, _profiles(solve_rows))
    figures.draw(solve_rows, target, title, costs)
    matrix.draw(solve_rows, target, title, MATRIX_METRICS)


def _records(solves: Path) -> dict[str, dict]:
    found = {}
    for path in solves.glob("*/record.json"):
        record = json.loads(path.read_text())
        found[record.get("run_id", path.parent.name)] = record
    return found


def _case_verdicts(found: list[Phase]) -> dict:
    """(run, manifest) -> scorer -> version -> case -> its latest verdict.

    Case by case, so a score of a few cases, or of one scorer, refines the
    full score before it instead of hiding it.
    """
    latest = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
    for phase in found:
        if phase.phase != "score" or phase.status != "success":
            continue
        graded = [
            scorer
            for scorer, named in SCORERS.items()
            if not phase.scorers or named in phase.scorers
        ]
        for sample in samples(phase):
            case = (sample.metadata or {}).get("case") or str(sample.id)
            for scorer in graded:
                latest[(phase.run, phase.manifest)][scorer][phase.version][
                    case
                ] = {
                    "verdict": verdict(sample, scorer),
                    "explanation": explanation(sample, scorer),
                    "phase": phase,
                }
    return latest


def _defect_verdicts(found: list[Phase]) -> dict:
    """(run, manifest) -> version -> defect case -> its latest class."""
    latest = defaultdict(lambda: defaultdict(dict))
    for phase in found:
        if phase.phase != "score" or phase.status != "success":
            continue
        if not set(DEFECT_SCORERS) <= set(phase.scorers):
            continue
        for sample in samples(phase):
            case = (sample.metadata or {}).get("case") or str(sample.id)
            kept, fixed = (verdict(sample, name) for name in DEFECT_SCORERS)
            latest[(phase.run, phase.manifest)][phase.version][case] = {
                "class": _defect_class(kept, fixed),
                "explanation": explanation(sample, DEFECT_SCORERS[0]),
                "phase": phase,
            }
    return latest


def _defect_class(kept: str, fixed: str) -> str:
    """One class from the two comparisons; unmeasured is not `changed`."""
    if "error" in (kept, fixed):
        return "error"
    if kept == "pass":
        return "preserved"
    if fixed == "pass":
        return "repaired"
    return "changed"


def _defects(row: dict, sample: str, versions: dict | None) -> list[dict]:
    """Count a solve's defect cases into its row; return their case rows."""
    if not versions:
        return []
    version = max(versions)
    graded = versions[version]
    rows = []
    for case, seen in sorted(graded.items()):
        rows.append(
            {
                "run": row["run"],
                "manifest": row["manifest"],
                "profile": row["profile"],
                "case": case,
                "scorer": "defect",
                "verdict": seen["class"],
                "defect": contract(sample, case)["defect"]["kind"],
                "scored_version": version,
                "judge": "",
                "scored_at": seen["phase"].created,
                "explanation": seen["explanation"],
            }
        )
    row["defects"] = len(graded)
    row["defects_version"] = version
    for name in DEFECT_CLASSES:
        row[f"defects_{name}"] = sum(
            seen["class"] == name for seen in graded.values()
        )
    return rows


def _manifests(run: str, record: dict, scored: list) -> list[str]:
    name = record.get("manifest_name")
    if name:
        return [name]
    return sorted({m for r, m in scored if r == run})


def _base(run: str, record: dict, solve: Phase | None, kept: Path) -> dict:
    row = {
        "run": run,
        "sample": record.get("sample", ""),
        "solved_version": record.get("manifest_version") or "",
        "profile": record.get("profile", ""),
        "agent": record.get("agent", ""),
        "answer_model": record.get("answer_model", ""),
        "reasoning_effort": record.get("reasoning_effort", ""),
    }
    patch = kept / "diff.patch"
    if patch.is_file():
        row.update(diffstat.count(patch))
    if solve is None:
        row["solve_status"] = "no-log"
        return row
    summary = samples(solve)[0]
    row["solve_status"] = "error" if summary.error else "success"
    row["solve_limit"] = summary.limit or ""
    row["solve_wall_s"] = solve.wall_s
    row["solve_working_s"] = round(summary.working_time or 0, 1)
    row["turns"] = summary.turn_count or ""
    row["messages"] = summary.message_count or ""
    totals = defaultdict(int)
    for usage in (summary.model_usage or {}).values():
        for field, column in USAGE.items():
            totals[column] += getattr(usage, field) or 0
    row.update(totals)
    return row


def _graded(
    base: dict, manifest: str, by_scorer: dict | None, current: dict
) -> tuple[dict, list]:
    row = {**base, "manifest": manifest}
    if not by_scorer:
        return row, []
    cases, gates, errors = [], [], 0
    expected = current.get(manifest)
    for scorer, short in SHORT.items():
        if expected and SCORERS[scorer] not in expected["scorers"]:
            continue
        versions = by_scorer.get(scorer)
        if not versions:
            gates.append("missing")
            continue
        version = max(versions)
        graded = versions[version]
        tally = defaultdict(int)
        judges = set()
        for case, seen in sorted(graded.items()):
            phase = seen["phase"]
            judge = phase.profile if scorer == "trace_similarity" else ""
            judges.add(judge)
            tally[seen["verdict"]] += 1
            cases.append(
                {
                    "run": row["run"],
                    "manifest": manifest,
                    "profile": row["profile"],
                    "case": case,
                    "scorer": scorer,
                    "verdict": seen["verdict"],
                    "scored_version": version,
                    "judge": judge,
                    "scored_at": phase.created,
                    "explanation": seen["explanation"],
                }
            )
        if expected and expected["version"] == version:
            tally["missing"] = len(set(expected["cases"]) - set(graded))
        row[f"{short}_gate"] = _gate(tally)
        row[f"{short}_passed"] = tally["pass"]
        row[f"{short}_cases"] = len(graded) + tally["missing"]
        row[f"{short}_version"] = version
        row[f"{short}_scored_at"] = max(
            seen["phase"].created for seen in graded.values()
        )
        if scorer == "trace_similarity":
            row["trace_judge"] = "+".join(sorted(judges))
        gates.append(row[f"{short}_gate"])
        errors += tally["error"]
    row["case_errors"] = errors
    row["gate"] = _reduce(gates)
    return row, cases


def _gate(tally: dict) -> str:
    return _reduce(
        [name for name in ("fail", "error", "missing") if tally[name]]
    )


def _reduce(gates: list[str]) -> str:
    """A gate never averages: one fail fails, one unmeasured is not a pass."""
    if "fail" in gates:
        return "fail"
    if "error" in gates:
        return "error"
    if "missing" in gates:
        return "incomplete"
    return "pass"


def _profiles(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[(row["manifest"], row["profile"])].append(row)
    out = []
    for (manifest, profile), group in sorted(groups.items()):
        gates = [r.get("gate", "") for r in group]
        passes = gates.count("pass")
        out.append(
            {
                "manifest": manifest,
                "profile": profile,
                "answer_model": group[0]["answer_model"],
                "solves": len(group),
                "gate_pass": passes,
                "gate_fail": gates.count("fail"),
                "gate_error": gates.count("error"),
                "gate_incomplete": gates.count("incomplete"),
                "gate_pass_rate": _rate(passes, passes + gates.count("fail")),
                "parity_case_rate": _case_rate(group, "parity"),
                "trace_case_rate": _case_rate(group, "trace"),
                "defects": _total(group, "defects"),
                "defects_preserved": _total(group, "defects_preserved"),
                "defects_repaired": _total(group, "defects_repaired"),
                "defects_changed": _total(group, "defects_changed"),
                "median_solve_s": _median(group, "solve_working_s"),
                "median_output_tokens": _median(group, "output_tokens"),
                "median_reasoning_tokens": _median(group, "reasoning_tokens"),
                "median_total_tokens": _median(group, "total_tokens"),
                "median_diff_lines": _median(group, "diff_lines"),
            }
        )
    return out


def _rate(part: int, whole: int) -> float | str:
    return round(part / whole, 3) if whole else ""


def _case_rate(rows: list[dict], short: str) -> float | str:
    passed = sum(r.get(f"{short}_passed") or 0 for r in rows)
    total = sum(r.get(f"{short}_cases") or 0 for r in rows)
    return _rate(passed, total)


def _total(rows: list[dict], column: str) -> int | str:
    """A sum over the solves that have the column; none is blank, not 0."""
    values = [r[column] for r in rows if r.get(column) not in (None, "")]
    return sum(values) if values else ""


def _median(rows: list[dict], column: str) -> float | str:
    values = [r[column] for r in rows if r.get(column) not in (None, "")]
    return round(median(values), 1) if values else ""


def _write(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, restval="")
        writer.writeheader()
        writer.writerows(rows)
