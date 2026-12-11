"""The solve and score phases of every run, as the Inspect logs hold them.

Only headers and sample summaries are read: a solve log carries the whole
conversation, and none of it is needed to count time and tokens.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from inspect_ai.log import (
    EvalSampleSummary,
    read_eval_log,
    read_eval_log_sample_summaries,
)

PASSED = "C"
FAILED = "I"


@dataclass(frozen=True)
class Phase:
    path: Path
    run: str
    sample: str
    phase: str
    profile: str
    manifest: str
    version: int
    scorers: tuple[str, ...]
    created: str
    status: str
    wall_s: float
    time_limit_s: int | None


def phases(logs: Path) -> list[Phase]:
    """Every finished phase that names a run, oldest first."""
    found = []
    for path in sorted(logs.glob("*.eval")):
        try:
            log = read_eval_log(str(path), header_only=True)
        except Exception as error:  # noqa: BLE001
            print(f"skipped {path.name}: {error}")
            continue
        args = log.eval.task_args or {}
        meta = log.eval.metadata or {}
        run = args.get("run") or meta.get("run")
        if not run or log.status == "started":
            continue
        stats = log.stats
        wall = 0.0
        if stats.started_at and stats.completed_at:
            wall = _seconds(stats.started_at, stats.completed_at)
        found.append(
            Phase(
                path=path,
                run=run,
                sample=meta.get("sample", ""),
                phase=args.get("phase", ""),
                profile=args.get("profile") or "",
                manifest=meta.get("manifest", ""),
                version=int(meta.get("version", 0)),
                scorers=tuple(meta.get("scorers") or ()),
                created=log.eval.created,
                status=log.status,
                wall_s=wall,
                time_limit_s=log.eval.config.time_limit,
            )
        )
    return found


def samples(phase: Phase) -> list[EvalSampleSummary]:
    return read_eval_log_sample_summaries(str(phase.path))


def verdict(sample: EvalSampleSummary, scorer: str) -> str:
    """`pass`, `fail`, or `error`: a case the scorer never graded."""
    score = (sample.scores or {}).get(scorer)
    if score is None or sample.error:
        return "error"
    if score.value == PASSED:
        return "pass"
    if score.value == FAILED:
        return "fail"
    return "error"


def explanation(sample: EvalSampleSummary, scorer: str) -> str:
    if sample.error:
        return str(sample.error).splitlines()[0]
    score = (sample.scores or {}).get(scorer)
    if score is None or not score.explanation:
        return ""
    return score.explanation.splitlines()[0]


def _seconds(start: str, end: str) -> float:
    began = datetime.fromisoformat(start)
    ended = datetime.fromisoformat(end)
    return round((ended - began).total_seconds(), 1)
