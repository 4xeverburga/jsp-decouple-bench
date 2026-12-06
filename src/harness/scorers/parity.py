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
comparison twice, outside the gate: against `expect.json` (the tree kept
the bug) and against `repaired.json` (it fixed it as the reference repair
does). Neither is a pass or a fail of the solve, so both reduce by `share`.
"""

from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, scorer
from inspect_ai.solver import TaskState

import settings
from src.core.cases.cases import EXPECT, REPAIRED, golden, rows_differing
from src.core.cases.delta import summary

from .metrics import all_must_pass, share
from .observation import observation


def _db_differences(
    slug: str, case: str, reference: str, deltas: dict
) -> tuple[list[str], dict]:
    """The tables that differ, and what they actually changed.

    The delta is returned, not just its name: "db:Vote differs" is a label,
    while "Vote inserted 0!=1" is the bug.
    """
    tables = rows_differing(slug, case, reference, deltas)
    return (
        [f"db:{table}" for table in tables],
        {table: deltas[table] for table in tables},
    )


def _screenshot(staged: str | None, keep: bool) -> str | None:
    """Keep a failure's picture; a pass drops only its own.

    The staged name carries a random suffix, so concurrent runs of the same
    case cannot land on one path.
    """
    if not staged:
        return None
    if keep:
        return staged
    (settings.ROOT / staged).unlink(missing_ok=True)
    return None


def _compared(slug: str, reference: str, shared: bool):
    """Grade the case this sample names against one of its goldens.

    `shared` says another scorer of the task reads the same picture, so
    a pass here must not delete it: a defect case's page is kept either
    way, it is the evidence of which way the tree went.
    """

    async def score(state: TaskState, target_state: Target) -> Score:
        seen = observation(state)
        case = seen["case"]
        trace = seen["trace"]
        failure = seen["failure"]
        rows, detail = _db_differences(slug, case, reference, seen["deltas"])
        frozen = golden(slug, case, reference)["db"]["tables"]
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
                    "reference": reference,
                    "artifacts": [],
                    "db": rows,
                    "db_delta": detail,
                    "screenshot": shot,
                    "trace": trace,
                },
            )

        artifacts = seen["artifacts"][reference]
        browser = artifacts["differing"]
        differing = browser + rows
        shot = _screenshot(artifacts["screenshot"], shared or bool(differing))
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
                "reference": reference,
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
    return _compared(slug, EXPECT, False)


@scorer(metrics=[share()])
def defect_preserved(slug: str) -> scorer:
    """A defect case against the pristine app: the tree kept the bug."""
    return _compared(slug, EXPECT, True)


@scorer(metrics=[share()])
def defect_repaired(slug: str) -> scorer:
    """A defect case against the repaired pin: the tree fixed the bug."""
    return _compared(slug, REPAIRED, True)
