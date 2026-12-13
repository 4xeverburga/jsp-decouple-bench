"""Inspect task types: `decouple_slice` and `oneshot_decoupling`.

`python main.py task` runs the solve phase of one manifest;
`python main.py score` runs the score phase on the tree it kept.

Inspect loads tasks from a *file* and finds them by parsing that file's AST
for `@task` decorators, so the task definitions live here, at the repository
root, and nothing else does. The bench's own logic is `src/core/`, its
Inspect adapter `src/harness/`, and the verbs that drive these tasks are
`src/harness/cli.py`.

Every task is addressed by a **manifest id** — the unit of work, naming a
sample, a slice, a task type and the cases that slice is graded against. The
two task types differ only in their work order: `decouple_slice` names one
feature boundary, `oneshot_decoupling` names the whole app, and both list the
cases they are graded on, so one sample per case serves either.

    inspect eval main.py@oneshot_decoupling \
        -T manifest_id=14 -T phase=score -T run=<id> \
        -T profile=judge-claude-haiku-5.5-high --model mockllm/model

`profile` is the profile of the phase that runs. In a solve it names a
`solve_profiles` entry of `tasks-config.yaml`: who solves, and the model that
answers it. In a score it names a `score_profiles` entry: the model that
judges the spans. A score labels itself with the solve profile from the
run's own record, so a re-score of last week's tree carries the profile that
produced it.

`scorers` and `cases` are what a score grades: names from the manifest's own
lists, given as YAML (`-T scorers=[functional_parity]`). A solve is handed
the whole lists and reads neither; it is the same task, with one signature.

A manifest's defect cases (`scope.defects`) are graded by a score of their
own, with `defect_preserved` in place of the gates: the same task, over
other cases, reduced by a share and never a gate.
"""

import os
import sys
import uuid
from pathlib import Path

from inspect_ai import Task, task
from inspect_ai.event import SampleLimitEvent
from inspect_ai.log import transcript
from inspect_ai.model import GenerateConfig, Model, get_model
from inspect_ai.solver import TaskState
from inspect_ai.util import sandbox as host_sandbox

sys.path.insert(0, str(Path(__file__).resolve().parent))

import settings  # noqa: E402
from src.core import solves  # noqa: E402
from src.core.compose import solve_compose  # noqa: E402
from src.core.seeds import manifest as load_manifest  # noqa: E402
from src.core.seeds import task_type  # noqa: E402
from src.harness import agents, samples  # noqa: E402
from src.harness.label import solved_by  # noqa: E402
from src.harness.replay import replayed_case  # noqa: E402
from src.harness.scorers import (  # noqa: E402
    defect_preserved,
    parity,
    trace_similarity,
)


def _scorers(chosen: dict, score_profile: str, scorers: list[str]) -> list:
    builders = {
        "functional_parity": lambda: parity(chosen["sample"]),
        "defect_preserved": lambda: defect_preserved(chosen["sample"]),
        "trace_similarity": lambda: trace_similarity(
            chosen["sample"],
            chosen["scope"]["trace"],
            score_profile,
            settings.score_profile(score_profile),
        ),
    }
    return [builders[name]() for name in scorers]


async def capture_solution(state: TaskState) -> None:
    """Keep the tree the agent left, so a score can be re-run without it."""
    run = state.metadata["run"]
    resolved = state.metadata["resolved"]
    agent = resolved["agent"]
    checkout = Path(settings.checkout())
    solves.capture(
        run,
        checkout,
        checkout.parent / "baseline",
        {
            # The name a run was asked for, and what it meant at the time:
            # a profile can be edited after the run, its record cannot.
            "profile": state.metadata["profile"],
            **resolved,
            # The CLI's name is only the wire format; this is what answered.
            "model": resolved["answer_model"],
            "manifest_id": state.metadata["manifest_id"],
            # What the id meant when this ran, so a score can refuse a
            # manifest that has since come to mean another task.
            "manifest_name": state.metadata["manifest"],
            "sample": state.metadata["slug"],
            # A manifest's prompt is versioned, so a tree from one version
            # cannot be compared with another: say which one produced it.
            "manifest_version": state.metadata["manifest_version"],
            "prompts": state.metadata["prompts"],
            # How the solve ended and what it was allowed, kept here
            # because the eval log can be moved or lost and the tree
            # alone cannot tell a finished agent from one cut off.
            "solve_time_limit_minutes": load_manifest(
                state.metadata["manifest_id"]
            )["solve_time_limit_minutes"],
            "limit": _limit_hit(),
            # Solves before this key ran with no limit on a shell command.
            "command_timeout_s": agents.command_timeout(
                agent, settings.SOLVE_COMMAND_TIMEOUT_S
            ),
        },
    )
    await _keep_agent(run, agent)


def _limit_hit() -> dict | None:
    """The limit that ended the sample, from its transcript; `None`: none."""
    for event in reversed(transcript().events):
        if isinstance(event, SampleLimitEvent):
            return {
                "type": event.type,
                "limit": event.limit,
                "message": event.message,
            }
    return None


# Outside the state directory, so the archive does not contain itself.
SESSION_ARCHIVE = "/tmp/agent-session.tar"


async def _keep_agent(run: str, agent: str) -> None:
    """Copy a CLI session record out before the sandbox is removed.

    The library hands the agent's stdout back in memory and drops it after
    the run, so CLI tool calls are kept from the agent's state directory.
    Native ReAct has no separate state directory; its tool calls are in the
    Inspect eval log.

    The archive goes through a file, not through `exec`'s stdout: Inspect
    keeps only the last 10 MiB of that, and a session past ~7.5 MB came
    out as the tail of a tar with its database missing. `read_file` raises
    past its own limit instead of truncating, so a copy that fails says so.
    """
    state = agents.state(agent)
    if state is None:
        return
    try:
        box = host_sandbox()
    except Exception:  # no sandbox left
        return
    try:
        done = await box.exec(
            ["tar", "-cf", SESSION_ARCHIVE, "-C", state, "."]
        )
        if done.returncode != 0:
            raise RuntimeError(done.stderr.strip())
        archive = await box.read_file(SESSION_ARCHIVE, text=False)
    except Exception as error:
        print(
            f"run {run}: the {agent} session record was not kept: {error}",
            file=sys.stderr,
        )
        return
    solves.keep_agent(run, archive)


# The answering provider's gateway rejects a request that carries no session
# header, and the id is only there so one run's calls group together. A
# provider that does not know the header ignores it.
SESSION_HEADER = "x-opencode-session"


def _answer_model(resolved: dict, max_retries: int | None) -> Model:
    """The model that answers the agent's calls, whatever they were named.

    A Model instance, not a name: resolving a bare string builds a model
    without the args the eval was given, and a gateway that needs a routing
    header rejects that one. Because it is built here it is not the eval's
    active model, and Inspect merges the eval's `--reasoning-effort` and
    `-M` only into that one — so the profile's effort and arguments are
    set on this model directly, or they would never reach a request.

    `max_retries` is the task type's `solve_max_retries`. A provider at its
    usage limit answers 429 for as long as it is at it, and Inspect's own
    retry is unbounded, so a smoke test would wait out its whole budget
    without the agent ever acting; a bound makes it an `error` instead.
    `None` is a real answer there: the decoupling types keep retrying.
    """
    session = os.environ.get("OPENCODE_SESSION_ID")
    if session is None:
        session = uuid.uuid4().hex
    return get_model(
        resolved["answer_model"],
        config=GenerateConfig(
            reasoning_effort=resolved["reasoning_effort"],
            max_retries=max_retries,
        ),
        default_headers={SESSION_HEADER: session},
        **resolved["model_args"],
    )


def _manifest_task(
    manifest_id: int,
    phase: str,
    run: str,
    profile: str,
    scorers: list[str],
    cases: list[str],
    expected_type: str,
) -> Task:
    chosen = load_manifest(manifest_id)
    if chosen["task_type"] != expected_type:
        raise ValueError(
            f"manifest {manifest_id} is {chosen['task_type']}, "
            f"not {expected_type}"
        )
    kind = task_type(chosen["task_type"])
    metadata = {
        "manifest": chosen["name"],
        "task_type": chosen["task_type"],
        "sample": chosen["sample"],
        "version": chosen["version"],
        "prompts": chosen["prompts"],
    }
    # Two budgets, because they bound different things. A solve is the
    # agent's own working time; a score is stack builds and case replays,
    # which has nothing to do with how long an agent may think. Both come
    # from the manifest — the only place a run's length is decided — and
    # neither has a default here (AGENTS.md rule 10).

    if phase == "solve":
        resolved = settings.solve_profile(profile)
        return Task(
            dataset=samples.for_solving(manifest_id, run, profile, resolved),
            solver=agents.solver_for(
                resolved["agent"],
                _answer_model(resolved, kind["solve_max_retries"]),
                resolved["agent_model"],
                resolved["agent_version"],
                settings.SOLVE_ROOT,
                resolved["compaction"],
                resolved["context_window"],
                resolved["compaction_threshold"],
                settings.SOLVE_COMMAND_TIMEOUT_S,
            ),
            cleanup=capture_solution,
            description=kind["description"],
            metadata=metadata,
            time_limit=chosen["solve_time_limit_minutes"] * 60,
            sandbox=("docker", str(solve_compose(chosen["sample"]))),
        )

    if phase == "score":
        # Which solve produced the tree, from its record: the label every
        # verdict in this log is read against.
        record = solves.read(run)
        metadata["solve_profile"] = record["profile"]
        metadata["run"] = run
        # What this log grades. A score of part of the manifest says so
        # in its own metadata, so it cannot be read as the whole grade.
        metadata["scorers"] = scorers
        metadata["cases"] = cases
        metadata["topology"] = chosen["bindings"]["stack"]["topology"]
        return Task(
            dataset=samples.for_scoring(manifest_id, cases),
            # The case is played once, here; every scorer judges that run.
            solver=[
                replayed_case(
                    chosen["sample"],
                    chosen["bindings"]["db"]["options"],
                    chosen["bindings"]["stack"]["topology"],
                )
            ],
            scorer=_scorers(chosen, profile, scorers),
            description=kind["description"],
            metadata=metadata,
            model=solved_by(record["model"]),
            time_limit=chosen["score_time_limit_minutes"] * 60,
        )

    raise ValueError(f"unknown task phase: {phase}")


@task
def decouple_slice(
    manifest_id: int,
    phase: str,
    run: str,
    profile: str,
    scorers: list[str],
    cases: list[str],
) -> Task:
    """Run the solve or score phase for a decouple_slice manifest."""
    return _manifest_task(
        manifest_id,
        phase,
        run,
        profile,
        scorers,
        cases,
        "decouple_slice",
    )


@task
def oneshot_decoupling(
    manifest_id: int,
    phase: str,
    run: str,
    profile: str,
    scorers: list[str],
    cases: list[str],
) -> Task:
    """Run the solve or score phase for an oneshot_decoupling manifest."""
    return _manifest_task(
        manifest_id,
        phase,
        run,
        profile,
        scorers,
        cases,
        "oneshot_decoupling",
    )


@task
def dummy_file(
    manifest_id: int,
    phase: str,
    run: str,
    profile: str,
    scorers: list[str],
    cases: list[str],
) -> Task:
    """Smoke test only: one new file, no app work.

    The tree comes back with exactly one added file and nothing else
    changed, so `functional_parity` — which only observes the running app —
    is green by construction. The signal is the run's `diff.patch`: it is
    the only place that says whether the agent acted at all. A green parity
    here says the pipeline works, not that an agent can modernize anything.
    """
    return _manifest_task(
        manifest_id,
        phase,
        run,
        profile,
        scorers,
        cases,
        "dummy_file",
    )


@task
def agent_probe(
    manifest_id: int,
    phase: str,
    run: str,
    profile: str,
    scorers: list[str],
    cases: list[str],
) -> Task:
    """Probe only: read a few files, write one, stop. No app work.

    `dummy_file` proves an agent acts at all; it cannot prove an agent ever
    stops researching, because it has no read phase. Here the read phase
    comes first, so the run's `diff.patch` says whether the agent turned
    reading into an edit. Parity is green by construction, as with
    `dummy_file`, and says nothing about the agent.
    """
    return _manifest_task(
        manifest_id,
        phase,
        run,
        profile,
        scorers,
        cases,
        "agent_probe",
    )


if __name__ == "__main__":
    from src.harness.cli import main

    main(sys.argv[1:])
