"""One row per scored solve, one per graded case, one per profile.

A run's verdict is its latest successful score by the one judge asked for:
verdicts of two judges are never mixed in one table. A solve the judge has
not scored yet still gets a row, with its score columns empty, so what is
missing shows.
"""

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

from . import diffstat, figures
from .logs import Phase, explanation, phases, samples, verdict

SOLVE_COLUMNS = [
    "run",
    "sample",
    "manifest",
    "solved_version",
    "scored_version",
    "profile",
    "agent",
    "answer_model",
    "reasoning_effort",
    "judge",
    "scored_at",
    "gate",
    "parity_gate",
    "parity_passed",
    "parity_cases",
    "trace_gate",
    "trace_passed",
    "trace_cases",
    "case_errors",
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
    "score_wall_s",
]
CASE_COLUMNS = [
    "run",
    "sample",
    "manifest",
    "scored_version",
    "profile",
    "case",
    "scorer",
    "verdict",
    "explanation",
]
PROFILE_COLUMNS = [
    "sample",
    "manifest",
    "profile",
    "answer_model",
    "solves",
    "scored",
    "gate_pass",
    "gate_fail",
    "gate_error",
    "gate_pass_rate",
    "parity_case_rate",
    "trace_case_rate",
    "median_solve_s",
    "median_output_tokens",
    "median_reasoning_tokens",
    "median_total_tokens",
    "median_diff_lines",
]
SCORERS = {"parity": "parity", "trace_similarity": "trace"}
USAGE = {
    "input_tokens": "input_tokens",
    "input_tokens_cache_read": "cache_read_tokens",
    "input_tokens_cache_write": "cache_write_tokens",
    "output_tokens": "output_tokens",
    "reasoning_tokens": "reasoning_tokens",
    "total_tokens": "total_tokens",
}


def report(logs: Path, solves: Path, out: Path, judge: str) -> Path:
    records = _records(solves)
    found = phases(logs)
    solved = _latest(
        p for p in found if p.phase == "solve" and p.status == "success"
    )
    scored = _latest_scores(found, judge)

    solve_rows, case_rows = [], []
    for run, record in sorted(records.items()):
        base = _base(run, record, solved.get(run), solves / run)
        manifests = _manifests(run, record, scored)
        if not manifests:
            if record.get("manifest_name"):
                solve_rows.append(_unscored(base, record))
            continue
        for manifest in manifests:
            phase = scored[(run, manifest)]
            row, cases = _graded(base, phase, judge)
            solve_rows.append(row)
            case_rows.extend(cases)

    target = out / judge
    target.mkdir(parents=True, exist_ok=True)
    profile_rows = _profiles(solve_rows)
    _write(target / "solves.csv", SOLVE_COLUMNS, solve_rows)
    _write(target / "cases.csv", CASE_COLUMNS, case_rows)
    _write(target / "profiles.csv", PROFILE_COLUMNS, profile_rows)
    figures.draw(solve_rows, target, judge)
    return target


def _records(solves: Path) -> dict[str, dict]:
    found = {}
    for path in solves.glob("*/record.json"):
        record = json.loads(path.read_text())
        found[record.get("run_id", path.parent.name)] = record
    return found


def _latest(chosen) -> dict[str, Phase]:
    latest = {}
    for phase in chosen:
        latest[phase.run] = phase
    return latest


def _latest_scores(found: list[Phase], judge: str) -> dict:
    latest = {}
    for phase in found:
        if (
            phase.phase == "score"
            and phase.profile == judge
            and phase.status == "success"
        ):
            latest[(phase.run, phase.manifest)] = phase
    return latest


def _manifests(run: str, record: dict, scored: dict) -> list[str]:
    name = record.get("manifest_name")
    if name:
        return [name] if (run, name) in scored else []
    return sorted(m for r, m in scored if r == run)


def _base(run: str, record: dict, solve: Phase | None, kept: Path) -> dict:
    row = {
        "run": run,
        "sample": record.get("sample", ""),
        "manifest": record.get("manifest_name") or "",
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


def _unscored(base: dict, record: dict) -> dict:
    return {**base, "manifest": record["manifest_name"]}


def _graded(base: dict, phase: Phase, judge: str) -> tuple[dict, list]:
    row = {
        **base,
        "manifest": phase.manifest,
        "scored_version": phase.version,
        "judge": judge,
        "scored_at": phase.created,
        "score_wall_s": phase.wall_s,
    }
    cases = []
    counts = defaultdict(lambda: defaultdict(int))
    for sample in samples(phase):
        case = (sample.metadata or {}).get("case") or str(sample.id)
        for scorer, short in SCORERS.items():
            if phase.scorers and not _graded_by(phase, scorer):
                continue
            seen = verdict(sample, scorer)
            counts[short][seen] += 1
            cases.append(
                {
                    "run": row["run"],
                    "sample": row["sample"],
                    "manifest": phase.manifest,
                    "scored_version": phase.version,
                    "profile": row["profile"],
                    "case": case,
                    "scorer": scorer,
                    "verdict": seen,
                    "explanation": explanation(sample, scorer),
                }
            )
    gates = []
    errors = 0
    for short in SCORERS.values():
        tally = counts.get(short)
        if not tally:
            continue
        total = sum(tally.values())
        row[f"{short}_passed"] = tally["pass"]
        row[f"{short}_cases"] = total
        row[f"{short}_gate"] = _gate(tally)
        gates.append(row[f"{short}_gate"])
        errors += tally["error"]
    row["case_errors"] = errors
    row["gate"] = _reduce(gates)
    return row, cases


def _graded_by(phase: Phase, scorer: str) -> bool:
    named = {"parity": "functional_parity"}.get(scorer, scorer)
    return named in phase.scorers


def _gate(tally: dict) -> str:
    if tally["error"]:
        return "error"
    return "fail" if tally["fail"] else "pass"


def _reduce(gates: list[str]) -> str:
    if not gates or "error" in gates:
        return "error"
    return "fail" if "fail" in gates else "pass"


def _profiles(rows: list[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[(row["sample"], row["manifest"], row["profile"])].append(row)
    out = []
    for (sample, manifest, profile), group in sorted(groups.items()):
        graded = [r for r in group if r.get("gate")]
        measured = [r for r in graded if r["gate"] != "error"]
        passes = sum(r["gate"] == "pass" for r in graded)
        out.append(
            {
                "sample": sample,
                "manifest": manifest,
                "profile": profile,
                "answer_model": group[0]["answer_model"],
                "solves": len(group),
                "scored": len(graded),
                "gate_pass": passes,
                "gate_fail": sum(r["gate"] == "fail" for r in graded),
                "gate_error": sum(r["gate"] == "error" for r in graded),
                "gate_pass_rate": _rate(passes, len(measured)),
                "parity_case_rate": _case_rate(graded, "parity"),
                "trace_case_rate": _case_rate(graded, "trace"),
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


def _median(rows: list[dict], column: str) -> float | str:
    values = [r[column] for r in rows if r.get(column) not in (None, "")]
    return round(median(values), 1) if values else ""


def _write(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, restval="")
        writer.writeheader()
        writer.writerows(rows)
