"""The bench's command line: `python main.py <verb>`.

One manifest takes two `inspect eval` runs, from two verbs: `task` lets the
agent work in the workspace built for it, and `score` grades the tree it
kept, whenever and as often as wanted. They are apart because the agent
needs an Inspect sandbox and the scorer does not: it starts the app's stack
itself, from the host. What two processes cannot hand each other is ours,
and it is all this file is:

- a run id, which names `out/solves/<id>/`;
- the checkout the scoring phase needs, rebuilt from that id's commit and
  patch, so a stale one cannot quietly grade the previous run's tree;
- the solve workspace, cut from the pin, which must carry no stack file.

Everything else is Inspect's own CLI (`inspect view`, `inspect log`) or
ruff, and `specs/behavior.md` shows the two commands by hand.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path

import yaml
from dotenv import dotenv_values
from inspect_ai.log import list_eval_logs, read_eval_log

import settings
from src.controls import coverage as measuring
from src.controls import mutation as mutating
from src.core import capture as freezing
from src.core import solves
from src.core.cases.cases import REPAIRED, golden_path, repair
from src.core.compose import sample_env, solve_compose
from src.core.seeds import manifest as load_manifest
from src.core.seeds import manifests as all_manifests
from src.core.seeds import pin
from src.harness import reporting

TASKS = settings.ROOT / "main.py"
# What grades a manifest's defect cases, in place of its own scorers.
DEFECT_SCORERS = ["defect_preserved", "defect_repaired"]


def _tool(name: str) -> list[str]:
    """A console script this venv provides, or uv as the fallback."""
    found = shutil.which(name)
    return [found] if found else ["uv", "run", name]


def _selection_args(scorers: list[str], cases: list[str]) -> list[str]:
    """What a score grades, as task arguments: YAML, so a JSON list."""
    return [
        "-T",
        f"scorers={json.dumps(scorers)}",
        "-T",
        f"cases={json.dumps(cases)}",
    ]


def _eval(
    spec: str,
    args: list[str],
    logs: str,
    env: dict[str, str],
    model: str,
) -> str:
    """One `inspect eval`; `model` is the eval's model. Returns its attempt.

    `model` is not what answers a solve's calls: the task builds that
    model itself, from the profile, with the profile's effort and
    arguments.

    The attempt is a fresh id, written to the log's eval metadata, and the
    only thing that tells this invocation's log apart: two scores of one
    run — side by side, or today's and last week's — share every task
    argument.
    """
    attempt = uuid.uuid4().hex
    argv = [
        *_tool("inspect"),
        "eval",
        spec,
        *args,
        "--metadata",
        f"attempt={attempt}",
        "--model",
        model,
        "--display",
        "plain",
        "--log-dir",
        logs,
    ]
    subprocess.run(
        argv, cwd=settings.ROOT, env={**os.environ, **env}, check=True
    )
    return attempt


def _require_success(logs: str, attempt: str, run: str, phase: str) -> None:
    """Stop unless the eval `attempt` names finished as a success.

    `inspect eval` exits 0 when a task errors or is interrupted, and a
    solve's cleanup still keeps the untouched tree. Scoring that tree would
    grade an agent that never ran as one that changed nothing, so a phase
    that did not succeed ends the run here, with Inspect's own reason.

    The log is found by its attempt, not by run and phase: those are
    shared by every score of one run, so they could name another one's.
    """
    for info in list_eval_logs(logs):
        header = read_eval_log(info, header_only=True)
        if header.eval.metadata.get("attempt") == attempt:
            if header.status == "success":
                return
            reason = header.error.message if header.error else header.status
            raise SystemExit(
                f"{phase} of run {run} did not succeed ({header.status}): "
                f"{reason}; log: {info.name}"
            )
    raise SystemExit(
        f"no {phase} log for run {run} (attempt {attempt}) in {logs}"
    )


def _spec(manifest_id: int) -> str:
    """The `@task` this manifest is graded by: its own type, by name."""
    chosen = load_manifest(manifest_id)
    return f"{TASKS.name}@{chosen['task_type']}"


def _build_toolbox(slug: str, workspace: Path) -> None:
    """Build the solve image, which carries the sample's Maven cache.

    `docker compose up` (what the sandbox runs) never rebuilds an image that
    already exists, and the first build of a toolbox downloads that whole
    cache: minutes, inside an eval whose sandbox startup has a timeout of its
    own. Building it here streams the download where it can be watched, and
    leaves the run with the image the `toolbox` target of its Containerfile
    describes.
    """
    subprocess.run(
        [
            "docker",
            "compose",
            "-f",
            str(solve_compose(slug)),
            "build",
            "workspace",
        ],
        env={
            **os.environ,
            "BENCH_CHECKOUT": str(workspace),
            "BENCH_SAMPLE_ENV": str(sample_env(slug)),
            "SOLVE_ROOT": settings.SOLVE_ROOT,
        },
        # stdout belongs to the driver (`run: <id>`); a build is chatter.
        stdout=sys.stderr,
        check=True,
    )


def solve(manifest_id: int, profile: str, run: str, logs: str) -> None:
    """Let the profile's agent work on a tree cut from the pin.

    The task resolves the profile itself, from `tasks-config.yaml`; this
    process resolves it too, because only it can hand the provider's
    credentials to `inspect eval` and name the model that answers.
    """
    resolved = settings.solve_profile(profile)
    chosen = load_manifest(manifest_id)
    slug = chosen["sample"]
    workspace = solves.materialise(Path(settings.checkout()), pin(slug))
    try:
        _build_toolbox(slug, workspace)
        attempt = _eval(
            _spec(manifest_id),
            [
                "-T",
                f"manifest_id={manifest_id}",
                "-T",
                "phase=solve",
                "-T",
                f"run={run}",
                "-T",
                f"profile={profile}",
                *_selection_args(chosen["scorers"], chosen["scope"]["cases"]),
            ],
            logs,
            {
                "BENCH_CHECKOUT": str(workspace),
                "BENCH_SAMPLE_ENV": str(sample_env(slug)),
                "SOLVE_ROOT": settings.SOLVE_ROOT,
                **settings.credentials(resolved),
            },
            resolved["answer_model"],
        )
        _require_success(logs, attempt, run, "solve")
    finally:
        _reclaim(slug, workspace.parent)
        _discard(workspace.parent)


def _reclaim(slug: str, path: Path) -> None:
    """Hand back what the sandbox's root left in the mounted checkout.

    The agent's builds write `target/` and logs as root over the bind
    mount, and this user cannot unlink them: one Kimi solve left 76 MB
    under the system's temporary directory. The solve image is on the
    host by now and runs as root, so it chowns them back, offline.
    """
    image = yaml.safe_load(solve_compose(slug).read_text())["services"][
        "workspace"
    ]["image"]
    subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--entrypoint",
            "chown",
            "-v",
            f"{path}:/residue",
            image,
            "-R",
            f"{os.getuid()}:{os.getgid()}",
            "/residue",
        ],
        capture_output=True,
    )


def _discard(path: Path) -> None:
    """Remove a run's temporary directory, best effort.

    The sandbox writes as root over the bind mount (logs/, target/), so
    the removal can hit files this user cannot unlink. The diff and the
    record are already written when this runs, so a
    leftover directory is residue, not a lost run — say so and move on
    instead of failing a run that succeeded.
    """
    try:
        shutil.rmtree(path)
    except (PermissionError, FileNotFoundError) as error:
        print(f"warning: {path} not fully removed: {error}", file=sys.stderr)


def score(
    manifest_id: int,
    run: str,
    score_profile: str,
    logs: str,
    scorers: list[str],
    cases: list[str],
) -> None:
    """Grade a run on its tree, cut again from the sample repo.

    The score profile names the judge `trace_similarity` asks; its
    credentials come from `bench.env`, like a solve profile's, and are read
    only when that scorer is among those graded. `scorers` and `cases` take
    names from the manifest's own lists; none given means all of them. The
    task labels the log with the solve profile from the run's record.

    The manifest's defect cases are graded after its gate cases, in a log
    of their own that no gate reads: all of them when nothing narrows the
    score, the ones named when `cases` names any, none when only `scorers`
    narrows it — they have no scorer of the manifest's to be chosen by.
    """
    judge = settings.score_profile(score_profile)
    if not solves.location(run).is_dir():
        raise SystemExit(f"no run {run}: {solves.location(run)} is missing")
    # What produced this tree, from the run's own record: a re-score of last
    # week's run must not be labelled with today's `bench.env`.
    record = solves.read(run)
    if "profile" not in record:
        raise SystemExit(
            f"run {run} predates run profiles: its record names no profile, "
            f"so its score cannot be labelled with one; solve it again"
        )
    chosen, wanted_cases, wanted_defects = _graded_cases(
        manifest_id, cases, scorers
    )
    _match(run, record, manifest_id, chosen)
    wanted_scorers = _chosen_scorers(chosen, scorers)
    slug = chosen["sample"]
    env_dir = sample_env(slug)
    credentials = dotenv_values(env_dir / ".env")
    judge_env = (
        settings.credentials(judge)
        if "trace_similarity" in wanted_scorers
        else {}
    )
    try:
        tree = solves.rebuild(run, Path(settings.checkout()))
    except RuntimeError as error:
        raise SystemExit(str(error)) from error
    try:
        if wanted_cases:
            _grade(
                manifest_id,
                run,
                score_profile,
                logs,
                wanted_scorers,
                wanted_cases,
                judge_env,
                credentials,
                tree,
            )
        if wanted_defects:
            _grade(
                manifest_id,
                run,
                score_profile,
                logs,
                DEFECT_SCORERS,
                wanted_defects,
                {},
                credentials,
                tree,
            )
    finally:
        _discard(tree.parent)


def _match(run: str, record: dict, manifest_id: int, chosen: dict) -> None:
    """Refuse a manifest that is not the task this run was solved for.

    A record without a manifest is a fixture (a no-op or a known-broken
    tree): it belongs to its sample, and any manifest of that sample may
    grade it. A different manifest version is allowed and is in the log.
    """
    if record["sample"] != chosen["sample"]:
        raise SystemExit(
            f"run {run} was solved on {record['sample']}; manifest "
            f"{manifest_id} ({chosen['name']}) grades {chosen['sample']}"
        )
    if "manifest_id" in record and record["manifest_name"] != chosen["name"]:
        raise SystemExit(
            f"run {run} was solved for {record['manifest_name']} (then "
            f"manifest {record['manifest_id']}); manifest {manifest_id} is "
            f"{chosen['name']}"
        )


def _grade(
    manifest_id: int,
    run: str,
    score_profile: str,
    logs: str,
    scorers: list[str],
    cases: list[str],
    judge_env: dict,
    credentials: dict,
    tree: Path,
) -> None:
    attempt = _eval(
        _spec(manifest_id),
        [
            "-T",
            f"manifest_id={manifest_id}",
            "-T",
            "phase=score",
            "-T",
            f"run={run}",
            "-T",
            f"profile={score_profile}",
            *_selection_args(scorers, cases),
            # Cases replay side by side: each stack picks its own port,
            # and `stack.running` bounds how many are up on the host.
            "--max-samples",
            str(settings.SCORE_MAX_SAMPLES),
        ],
        logs,
        {
            **{k: v for k, v in credentials.items() if v is not None},
            **judge_env,
            "BENCH_CHECKOUT": str(tree),
        },
        settings.SCORE_MODEL,
    )
    _require_success(logs, attempt, run, "score")


@contextmanager
def _pinned(slug: str):
    """The sample's pin cut into a tree, with the stack's env pointed at it.

    `BENCH_CHECKOUT` names the sample's repository on the way in, as it
    does for `task`: the pin is cut from it and only then becomes the tree
    the stack builds — the same env the scorer is given. The sample's
    synthetic credentials are loaded for the flows.
    """
    tree = solves.materialise(Path(settings.checkout()), pin(slug))
    previous_checkout = os.environ.get("BENCH_CHECKOUT")
    try:
        os.environ["BENCH_CHECKOUT"] = str(tree)
        credentials = dotenv_values(sample_env(slug) / ".env")
        for key, value in credentials.items():
            if value is not None:
                os.environ[key] = value
        yield tree
    finally:
        if previous_checkout is None:
            os.environ.pop("BENCH_CHECKOUT", None)
        else:
            os.environ["BENCH_CHECKOUT"] = previous_checkout
        _discard(tree.parent)


def _chosen_cases(manifest_id: int, cases: list[str]) -> tuple[dict, list]:
    chosen = load_manifest(manifest_id)
    wanted = cases or list(chosen["scope"]["cases"])
    unknown = sorted(set(wanted) - set(chosen["scope"]["cases"]))
    if unknown:
        raise SystemExit(f"manifest {manifest_id} has no case(s): {unknown}")
    return chosen, wanted


def _graded_cases(
    manifest_id: int, cases: list[str], scorers: list[str]
) -> tuple[dict, list, list]:
    """The manifest, the gate cases a score grades, and the defect cases.

    A defect case listed without both goldens is refused here, before a
    stack is built for it.
    """
    chosen = load_manifest(manifest_id)
    gate = list(chosen["scope"]["cases"])
    defects = list(chosen["scope"]["defects"])
    unknown = sorted(set(cases) - set(gate) - set(defects))
    if unknown:
        raise SystemExit(f"manifest {manifest_id} has no case(s): {unknown}")
    if cases:
        gate = [case for case in gate if case in cases]
        defects = [case for case in defects if case in cases]
    elif scorers:
        defects = []
    for case in defects:
        if not golden_path(chosen["sample"], case, REPAIRED).is_file():
            raise SystemExit(
                f"defect case {case} has no repaired.json: "
                f"capture --manifest {manifest_id} --repaired first"
            )
    return chosen, gate, defects


def _chosen_scorers(chosen: dict, scorers: list[str]) -> list[str]:
    """The manifest's scorers named here, in the manifest's own order."""
    wanted = scorers or list(chosen["scorers"])
    unknown = sorted(set(wanted) - set(chosen["scorers"]))
    if unknown:
        raise SystemExit(
            f"manifest {chosen['name']} has no scorer(s): {unknown}; "
            f"it grades {chosen['scorers']}"
        )
    return [name for name in chosen["scorers"] if name in wanted]


def capture(manifest_id: int, cases: list[str], repaired: bool) -> None:
    """Freeze a manifest's goldens from its pinned tree.

    Each case's stack picks its own port, as in scoring; the golden does
    not record it, because parity normalizes the base URL out and the span
    condenser erases hosts.

    With none named, the gate cases: a defect case's `expect.json` is
    frozen only when the case is named. `repaired` freezes the other
    golden of the defect cases, all of them or the ones named, each from
    the pin with its own `repair.patch` applied.
    """
    chosen = load_manifest(manifest_id)
    slug = chosen["sample"]
    gate = chosen["scope"]["cases"]
    defects = chosen["scope"]["defects"]
    options = chosen["bindings"]["db"]["options"]
    allowed = defects if repaired else [*gate, *defects]
    unknown = sorted(set(cases) - set(allowed))
    if unknown:
        kind = "defect case(s)" if repaired else "case(s)"
        raise SystemExit(f"manifest {manifest_id} has no {kind}: {unknown}")
    if not repaired:
        with _pinned(slug):
            freezing.run(slug, cases or list(gate), pin(slug), options)
        return
    for case in cases or list(defects):
        patch = repair(slug, case)
        if not patch.is_file():
            raise SystemExit(f"defect case {case} has no repair.patch")
        with _pinned(slug) as tree:
            try:
                solves.apply(tree, patch.read_bytes())
            except RuntimeError as error:
                raise SystemExit(f"{case}: {error}") from error
            freezing.repaired(slug, case, pin(slug), options)


def coverage(manifest_id: int, cases: list[str]) -> None:
    """Measure how much of its controller a manifest's cases reach.

    Out of band: the pinned tree, one stack per case with a coverage agent
    attached (`src/controls/coverage.py`). Nothing it writes is read
    by a score.
    """
    chosen, wanted = _chosen_cases(manifest_id, cases)
    with _pinned(chosen["sample"]) as tree:
        measuring.run(chosen, wanted, tree)


def mutation(manifest_id: int, cases: list[str]) -> None:
    """Measure whether a manifest's cases fail when its slice is wrong.

    Out of band, like `coverage`, whose per-case reports it reads to know
    which case reaches each line (`src/controls/mutation.py`).
    """
    chosen, wanted = _chosen_cases(manifest_id, cases)
    with _pinned(chosen["sample"]) as tree:
        print(mutating.run(chosen, wanted, tree))


def _mutation_verb(args: argparse.Namespace) -> None:
    mutation(args.manifest, args.case)


def _capture_verb(args: argparse.Namespace) -> None:
    capture(args.manifest, args.case, args.repaired)


def _coverage_verb(args: argparse.Namespace) -> None:
    coverage(args.manifest, args.case)


def _task(args: argparse.Namespace) -> None:
    # Always a fresh id: a reused one would wipe the earlier run's
    # workspace and overwrite its kept tree and record.
    run = uuid.uuid4().hex
    print(f"run: {run}", flush=True)
    solve(args.manifest, args.profile, run, args.logs)
    print(f"diff: {solves.location(run) / 'diff.patch'}")


def _score_verb(args: argparse.Namespace) -> None:
    score(
        args.manifest,
        args.run,
        args.score_profile,
        args.logs,
        args.scorer,
        args.case,
    )


def _report_verb(args: argparse.Namespace) -> None:
    target = reporting.report(
        Path(args.logs), settings.SOLVES, settings.REPORTS, args.sample
    )
    print(f"report: {target}")


def _manifests(_args: argparse.Namespace) -> None:
    for row in all_manifests():
        cases = len(row["scope"]["cases"])
        defects = len(row["scope"]["defects"])
        scorers = ",".join(row["scorers"])
        print(
            f"{row['id']:>3}  {row['name']:<24} {row['task_type']:<18} "
            f"{cases} case(s), {defects} defect(s)"
        )
        print(f"     scorers: {scorers}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Solve a manifest; score what a solve left, later.",
    )
    verbs = parser.add_subparsers(required=True)

    task = verbs.add_parser(
        "task", help="solve one manifest; prints the run id to score"
    )
    task.set_defaults(handler=_task)
    task.add_argument("--manifest", type=int, required=True)
    task.add_argument(
        "--profile",
        required=True,
        help="who solves it: a solve_profiles entry of tasks-config.yaml",
    )
    task.add_argument(
        "--logs", default=str(settings.LOGS), help="Inspect log dir"
    )

    graded = verbs.add_parser("score", help="grade a tree a solve kept")
    graded.set_defaults(handler=_score_verb)
    graded.add_argument("--manifest", type=int, required=True)
    graded.add_argument("--run", required=True)
    graded.add_argument(
        "--score-profile",
        required=True,
        help="who judges it: a score_profiles entry of tasks-config.yaml",
    )
    graded.add_argument(
        "--scorer",
        action="append",
        default=[],
        help=(
            "grade with this scorer only; repeatable, default is every "
            "scorer of the manifest. A partial score is labelled in its log"
        ),
    )
    graded.add_argument(
        "--case",
        action="append",
        default=[],
        help="case id; repeatable, default is every case of the manifest",
    )
    graded.add_argument(
        "--logs", default=str(settings.LOGS), help="Inspect log dir"
    )

    frozen = verbs.add_parser(
        "capture", help="freeze a case's golden from the pinned tree"
    )
    frozen.set_defaults(handler=_capture_verb)
    frozen.add_argument("--manifest", type=int, required=True)
    frozen.add_argument(
        "--case",
        action="append",
        default=[],
        help=(
            "case id; repeatable, default is every gate case of the "
            "manifest, or every defect case with --repaired"
        ),
    )
    frozen.add_argument(
        "--repaired",
        action="store_true",
        help=(
            "freeze repaired.json of the defect cases, each from the pin "
            "with its repair.patch applied"
        ),
    )

    measured = verbs.add_parser(
        "coverage",
        help="measure a manifest's handler and line coverage (out of band)",
    )
    measured.set_defaults(handler=_coverage_verb)
    measured.add_argument("--manifest", type=int, required=True)
    measured.add_argument(
        "--case",
        action="append",
        default=[],
        help="case id; repeatable, default is every case of the manifest",
    )

    mutated = verbs.add_parser(
        "mutation",
        help="measure whether the cases fail on a wrong slice (out of band)",
    )
    mutated.set_defaults(handler=_mutation_verb)
    mutated.add_argument("--manifest", type=int, required=True)
    mutated.add_argument(
        "--case",
        action="append",
        default=[],
        help="case id; repeatable, default is every case of the manifest",
    )

    reported = verbs.add_parser(
        "report",
        help="CSVs and figures of every solve of one sample",
    )
    reported.set_defaults(handler=_report_verb)
    reported.add_argument(
        "--sample", required=True, help="a sample slug of samples.json"
    )
    reported.add_argument(
        "--logs", default=str(settings.LOGS), help="Inspect log dir"
    )

    listed = verbs.add_parser("manifests", help="list them and their cases")
    listed.set_defaults(handler=_manifests)
    return parser


def main(argv: list[str]) -> None:
    args = _parser().parse_args(argv)
    args.handler(args)
