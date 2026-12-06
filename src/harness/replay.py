"""Replaying one case on the tree under test: observe once, judge many.

A case's stack is minutes to build and its flow is the expensive part of a
score, and every scorer needs the same run of it: `functional_parity` the
page and the rows it left, `trace_similarity` the spans that served it.
Playing the flow once per scorer would also mean grading two different runs
of the app. So the score phase's solver plays it, here, and leaves what it
saw in the sample's store; the scorers only compare.

    state.store["replay"] = {
        "case": ...,
        "failure": None | {"reason": ..., "screenshot": ...},
        "artifacts": None | {reference: {"differing": [...],
                                         "screenshot": ...}},
        "deltas": {table: delta},      # the tables the golden names
        "trace": "out/traces/<slug>/<case>-<hash>.jsonl" | None,
    }

What is stored is an observation, not a verdict: the deltas are the rows
the flow changed, keyed and filtered by the golden's own table specs, so
the scorer can compare them; whether they match is the scorer's call.

A gate case has one reference, `expect`. A defect case has `repaired` too,
and the page is compared with each: the one play answers both "kept the
bug" and "fixed it the obvious way".
"""

from inspect_ai.solver import Generate, Solver, TaskState, solver

import settings
from src.core.cases import db
from src.core.cases.cases import EXPECT, compare, golden, seed_digest
from src.core.observe import observe

from .scorers.observation import STORE_KEY


@solver
def replayed_case(slug: str, options: dict, references: list[str]) -> Solver:
    """Play the sample's case once on the tree under test, on its own stack.

    `options` is the manifest's `bindings.db.options`, as data, so the
    run's log records which database the rows were read from.
    `references` are the goldens the scorers of this task compare with.
    """
    target = db.Target.from_options(options)

    async def solve(state: TaskState, generate: Generate) -> TaskState:
        case = state.metadata["case"]
        for reference in references:
            frozen = golden(slug, case, reference)
            # Goldens frozen before seeds existed carry no key: no seed.
            if frozen.get("seed_sha256") != seed_digest(slug, case):
                raise RuntimeError(
                    f"{case}: seed.sql is not the one {reference}.json was "
                    f"captured on; capture the case again"
                )
        specs = golden(slug, case, EXPECT)["db"]["tables"]
        seen = await observe(slug, case, specs, target)
        state.store.set(
            STORE_KEY,
            {
                "case": case,
                "failure": seen.failure,
                "artifacts": (
                    None
                    if seen.artifacts is None
                    else {
                        reference: compare(
                            slug,
                            case,
                            reference,
                            seen.artifacts,
                            seen.screenshot,
                        )
                        for reference in references
                    }
                ),
                "deltas": seen.deltas,
                "trace": (
                    None
                    if seen.trace is None
                    else str(seen.trace.relative_to(settings.ROOT))
                ),
            },
        )
        return state

    return solve
