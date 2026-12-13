"""The samples: the code under test, and the behaviour being graded.

The scorer starts a fresh stack for every Sample, so a sample cannot be the
code alone — every case of a manifest would then share one database, and the
goldens were captured on a pristine one.

What identifies it is the CODE, not the task: a manifest is already fixed by
the task you invoked, so folding its id into the sample says nothing. The
case is the one thing that must appear, because it is what makes two samples
of the same commit distinct.

    id        mamute@7f4a0e55:vote-flow__upvote-increments-count
              project slug, commit, behaviour — a score can be quoted from it
    metadata  project_id, branch, commit, case, manifest, task type
    input     the work order (read when solving, unused when scoring)
"""

from inspect_ai.dataset import Sample

from src.core.seeds import manifest as load_manifest
from src.core.seeds import pin, sample, work_order


def code_id(slug: str, commit: str) -> str:
    """The code under test: which project, at which commit."""
    return f"{slug}@{commit[:8]}"


def _metadata(chosen: dict, commit: str) -> dict:
    record = sample(chosen["sample"])
    return {
        "project_id": record["project_id"],
        "branch": record["branch"],
        "slug": record["slug"],
        "commit": commit,
        "manifest": chosen["name"],
        "task_type": chosen["task_type"],
        # The work order is base prompt plus this manifest's ask, and the
        # ask is versioned: a solve's cleanup only ever sees sample
        # metadata, so the version has to travel here to be recorded.
        "manifest_version": chosen["version"],
        # Which contract and which ask it was joined from (`work_order`).
        "prompts": chosen["prompts"],
    }


def for_scoring(manifest_id: int, cases: list[str]) -> list[Sample]:
    """One sample per named case, each against the pinned commit."""
    chosen = load_manifest(manifest_id)
    commit = pin(chosen["sample"])
    code = code_id(chosen["sample"], commit)
    base = _metadata(chosen, commit)
    return [
        Sample(
            id=f"{code}:{case}",
            input=work_order(chosen),
            target="decoupled",
            metadata=dict(base, manifest_id=manifest_id, case=case),
        )
        for case in cases
    ]


def for_solving(
    manifest_id: int,
    run: str,
    profile: str,
    resolved: dict,
) -> list[Sample]:
    """One sample for the manifest: the agent works on the tree once.

    The profile is recorded, not used: its name, and the values it
    resolved to — what ran, at which version, the wire name it asked the
    bridge for, and the `answer_model` that actually answered, which is
    what a score has to be attributed to.
    """
    chosen = load_manifest(manifest_id)
    commit = pin(chosen["sample"])
    return [
        Sample(
            id=f"{code_id(chosen['sample'], commit)}:{chosen['name']}",
            input=work_order(chosen),
            target="decoupled",
            metadata=dict(
                _metadata(chosen, commit),
                manifest_id=manifest_id,
                run=run,
                profile=profile,
                resolved=resolved,
            ),
        )
    ]
