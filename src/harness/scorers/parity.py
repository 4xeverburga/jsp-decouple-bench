"""functional_parity as a scorer: one sample, one case.

Each case is its own Sample and gets its own stack, because the goldens
were captured against a pristine database and a case that ran after another
would see its rows. The score phase's solver (`src/harness/replay.py`) starts
that stack, plays the flow once and leaves what it saw; this only compares.

Two things are compared: the browser artifacts, and the database delta the
flow caused. The second is what makes the gate falsifiable — a submission
that moves the vote count in the DOM without writing the vote row passes the
first and fails the second.

The manifest's verdict is the metric, not this score: `all_must_pass`
reduces across samples, so a manifest passes only if every case does.

A defect case pins a bug of the pristine app, and is graded by this same
comparison, outside the gate: equal to its golden, the tree kept the bug;
different, the tree changed what the bug did. Neither is a pass or a fail
of the solve, so it reduces by `share`.
"""

from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, scorer
from inspect_ai.solver import TaskState

import settings
from src.core.cases.cases import golden, rows_differing
from src.core.cases.delta import summary

from .metrics import all_must_pass, share
from .observation import observation, unbuilt_score


def _db_differences(
    slug: str, case: str, deltas: dict
) -> tuple[list[str], dict]:
    """The tables that differ, and what they actually changed.

    The delta is returned, not just its name: "db:Vote differs" is a label,
    while "Vote inserted 0!=1" is the bug.
    """
    tables = rows_differing(slug, case, deltas)
    return (
        [f"db:{table}" for table in tables],
        {table: deltas[table] for table in tables},
    )


def _screenshot(staged: str | None, failed: bool) -> str | None:
    """Keep a failure's picture; a pass drops only its own.

    The staged name carries a random suffix, so concurrent runs of the same
    case cannot land on one path.
    """
    if not staged:
        return None
    if failed:
        return staged
    (settings.ROOT / staged).unlink(missing_ok=True)
    return None


def _compared(slug: str):
    """Grade the case this sample names, artifacts and rows both."""

    async def score(state: TaskState, target_state: Target) -> Score:
        seen = observation(state)
        failed = unbuilt_score(seen)
        if failed is not None:
            return failed
        case = seen["case"]
        trace = seen["trace"]
        failure = seen["failure"]
        rows, detail = _db_differences(slug, case, seen["deltas"])
        frozen = golden(slug, case)["db"]["tables"]
        expected = {table: frozen[table] for table in detail}
        if failure is not None:
            shot = _screenshot(failure["screenshot"], True)
            return Score(
                value=INCORRECT,
                answer=case,
                explanation=(
                    f"{case}=failed:{failure['reason']} "
                    f"[{summary({'tables': detail}, {'tables': expected})}]"
                ),
                metadata={
                    "case": case,
                    "artifacts": [],
                    "db": rows,
                    "db_delta": detail,
                    "screenshot": shot,
                    "trace": trace,
                },
            )

        artifacts = seen["artifacts"]
        browser = artifacts["differing"]
        differing = browser + rows
        shot = _screenshot(artifacts["screenshot"], bool(differing))
        return Score(
            value=INCORRECT if differing else CORRECT,
            answer=case,
            explanation=(
                f"{case}=pass"
                if not differing
                else f"{case}=differs:{','.join(differing)} "
                f"[{summary({'tables': detail}, {'tables': expected})}]"
            ),
            metadata={
                "case": case,
                "artifacts": browser,
                "db": rows,
                "db_delta": detail,
                "screenshot": shot,
                "trace": trace,
            },
        )

    return score


@scorer(metrics=[all_must_pass()])
def parity(slug: str) -> scorer:
    """Grade the case this sample names, artifacts and rows both."""
    return _compared(slug)


@scorer(metrics=[share()])
def defect_preserved(slug: str) -> scorer:
    """A defect case: the tree still plays the bug as the pin does."""
    return _compared(slug)
