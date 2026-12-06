"""Freezing a case's golden from the pristine pin.

A golden is what `functional_parity` compares a submission against, so it
has to come from the app as pinned, on a database no other case has
touched — never from the tree under test, and never hand-edited. This is
the old `case-capture` step, host-driven for the same reason scoring is:
the stack is a plain compose project and the browser is the host's.

    BENCH_CHECKOUT=../openclinica uv run python main.py capture --manifest 13

It cuts a tree from the pin, builds the sample's stack from it, runs each
case's flow once, and writes `expect.json` beside the `flow.py` that drove
it, and `trace.json` — the spans that served that same run, condensed — as
the base `trace_similarity` compares against. The table specs come from the
case's hand-written `case.json`; the values come from the run, so nothing
here decides what "correct" means.

One stack per case, because a golden assumes a pristine database: the case
that ran first would otherwise be part of the second one's baseline.

A defect case has a second golden, `repaired.json`: the same play on the
pin with the case's `repair.patch` applied (`repaired`). It is captured for
the reason `expect.json` is — what a fix looks like is the app's answer,
not the author's — and refused if it equals `expect.json`, because a case
that cannot tell the fix from the bug measures nothing.
"""

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import settings

from .cases import db
from .cases.cases import (
    EXPECT,
    REPAIRED,
    compare,
    contract,
    golden_path,
    rows_differing,
    seed_digest,
)
from .observe import observe
from .traces import base as trace_base


def _say(line: str) -> None:
    print(f"[capture] {line.rstrip()}", file=sys.stderr, flush=True)


async def one(
    slug: str, case: str, commit: str, target: db.Target, reference: str
) -> Path:
    """Freeze one case: its stack, its flow once, its rows before and after.

    The tree the stack builds is the caller's: the pin for `expect`, the
    pin plus the case's repair for `repaired`.
    """
    declared = contract(slug, case)["db"]["tables"]
    tables = {spec["name"]: spec for spec in declared}
    _say(f"{case}: starting a stack")
    seen = await observe(slug, case, tables, target)
    if seen.failure is not None:
        raise RuntimeError(
            f"{case}: the flow failed on the pin, so there is no golden to "
            f"freeze: {seen.failure['reason']} "
            f"(page: {seen.failure['screenshot']})"
        )
    if reference == REPAIRED:
        same = not (
            compare(slug, case, EXPECT, seen.artifacts, None)["differing"]
            or rows_differing(slug, case, EXPECT, seen.deltas)
        )
        if same:
            raise RuntimeError(
                f"{case}: the repaired pin plays exactly as expect.json, "
                f"so the case does not observe its defect"
            )
    if seen.trace is None:
        raise RuntimeError(
            f"{case}: the stack's collector left no spans; a base cannot be "
            f"frozen without them"
        )
    # A capture is by definition a run that "passed": the page it ended on
    # is interesting only when something differs.
    if seen.screenshot:
        (settings.ROOT / seen.screenshot).unlink(missing_ok=True)
    golden = {
        "sample": slug,
        "case": case,
        "sample_commit": commit,
        # Provenance, never compared: the scorer reads `db` and `artifacts`
        # only, so two captures of the same pin differ in this line alone.
        "captured_at": datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        ),
        # Replay refuses a golden whose seed has changed since.
        "seed_sha256": seed_digest(slug, case),
        "db": {"tables": seen.deltas},
        "artifacts": seen.artifacts,
    }
    path = golden_path(slug, case, reference)
    path.write_text(json.dumps(golden, indent=2) + "\n")
    _say(f"{case}: wrote {path.relative_to(settings.ROOT)}")
    # The base is what the pristine app does; a repair has none.
    if reference == EXPECT:
        spans = trace_base.freeze(slug, case, commit, seen.trace)
        _say(f"{case}: wrote {spans.relative_to(settings.ROOT)}")
    return path


def run(slug: str, cases: list[str], commit: str, options: dict) -> list[Path]:
    """Freeze `expect.json` of every named case, one stack each."""
    target = db.Target.from_options(options)
    written: list[Path] = []
    for case in cases:
        written.append(asyncio.run(one(slug, case, commit, target, EXPECT)))
    return written


def repaired(slug: str, case: str, commit: str, options: dict) -> Path:
    """Freeze one defect case's `repaired.json` from the tree in place.

    One case per call, because each repair is its own tree: the caller
    cuts the pin, applies that case's patch and points the stack at it.
    """
    target = db.Target.from_options(options)
    return asyncio.run(one(slug, case, commit, target, REPAIRED))
