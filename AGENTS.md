# AGENTS — the supervisor's contract

This repository runs a benchmark. The agent under evaluation never sees it and
never learns it is being measured. If you were handed a checkout and a prompt,
this file is not for you.

## What owns what

| thing | where |
|---|---|
| the code under test, its pin and stack entrypoint | `seeds/samples.json` |
| the graded cases, the defect cases beside them, and the run's budget | `seeds/manifests.json` |
| the work order: task-type contracts and each manifest's ask | `seeds/prompts/{task_types,manifests}/<name>/v<N>.md` |
| every parameter: timeouts, viewport, locale, models, paths | `settings.py` |
| the values of those parameters | `bench.env` (untracked, from `bench.env.example`) |
| the bench's own logic: stacks, plays, goldens, deltas, spans | `src/core/` |
| its Inspect adapter: CLI, replay solver, scorers | `src/harness/` |
| how strong the cases are, measured out of band | `src/controls/` (method), `samples/<sample>/{coverage,mutation}/` (reports) |
| agents the solve can run | `src/harness/agents/` |
| who solves a run: agent, its pin, the model that answers, its effort | a `solve_profiles` entry in `tasks-config.yaml` |
| who judges the spans: the model `trace_similarity` asks, its effort | a `score_profiles` entry in `tasks-config.yaml` |
| the credentials a profile names | `bench.env` |
| the answer key: flows and goldens | `samples/<sample>/cases/` |
| the stack, Containerfile, its .dockerignore, .env, OpenTelemetry collector | `samples/<sample>/env/` |
| starting and removing a case's stack | `src/core/stack.py` |
| the verdicts | `src/harness/scorers/` |
| direction, and what is parked | `ROADMAP.md` |

A manifest carries two budgets: `solve_time_limit_minutes` and
`score_time_limit_minutes`, required like every other field and seeded at
120 for the solve and 60 for the score.
They are separate because they bound different things — a solve is the
agent's own working time, a score is stack builds and case replays. They are
the only place a time limit lives: not the sample's `env/.env`, because one
sample is graded by tasks of very different length, and not `bench.env`,
because a run either fits the manifest it was asked for or is not a measurement.
`main.py` hands each to its own phase as Inspect's `time_limit`; exceeding it
ends the sample, it does not fail it.

A manifest also names its work order and its stack. `prompts` gives the
version of each half, `{"task_type": N, "ask": M}`: the contract
`seeds/prompts/task_types/<task_type>/vN.md` and the ask
`seeds/prompts/manifests/<name>/vM.md`. A contract is shared by many
manifests, so a new one is a new file, and each manifest that moves to it
bumps its own `version`. Nothing falls back to an older file.
`bindings.stack.topology` is `single` (one app process, the sample's
`compose.yaml`) or `split` (`split.yaml` layered over it: the same image
as `front` and `back`, two JVMs, one database, `front` given `back`'s
address and the JWT key). A split stack holds two `STACK_MAX_LIVE` slots.
Goldens, coverage and mutation are always measured on `single`.

Inspect owns the agent's sandbox, the run lifecycle and the logs. Scoring has
no sandbox: the scorer starts each case's stack itself, from the host. The
bench keeps only what no framework can supply: the work order, the case
corpus, the delta algorithm, and the shape rules. `specs/` describes the
modules and the lifecycle.

## Hard rules

1. **Never expose this repository to the agent.** Not the seeds, not the
   corpus, not the logs. It gets a checkout and a prompt.
2. **A prompt is a work order, not an exam.** No "benchmark", "golden",
   "case", "evaluation", no list of graded routes, and no word that says where
   it runs: "docker", "compose", "container", "sandbox". The toolchain is
   "already installed here". The agent reads exactly `work_order(manifest)`:
   a task type's contract plus the manifest's ask.
3. **Never leak scope.** Routes, case names and goldens are what the agent is
   judged on, never what it is given.
4. **One sample, one stack.** Every case gets its own stack, started by the
   scorer and removed after it, because the goldens were captured on a
   pristine database. This is why samples are (source, case) pairs and not
   just code.
5. **Determinism.** `en-US`, `UTC`, `1280x800`, a fresh database per sample.
   No time-, locale- or host-dependent behaviour anywhere.
6. **Credentials come from the sample's `env/.env`**, never from a prompt, a
   case or a flow.
7. **The bench owns the stack.** Compose, Containerfile, `.env` and the
   OpenTelemetry setup live in `samples/<sample>/env/`, never in the tree
   the agent gets. A pin carries none of them: preparing the sample is what
   keeps them out, and a solve refuses a tree that still has one.
8. **A gate never averages.** `all_must_pass` reduces across samples; a run
   passes only if every case passes.
9. **PEP 8, 79 columns**, enforced by `ruff` through `uv run`. Dependencies
   live in `pyproject.toml` and `uv.lock`, nowhere else.
10. **No defaults, no optional parameters, one place for configuration.**
    A function takes every value it needs as a required argument: no `= x`
    in a signature, no `None` that quietly means "use the usual", no
    `os.environ.get(name, fallback)`. Configuration lives in `settings.py`
    at the repository root and nowhere else; it reads `bench.env`, which is the
    only source of parameters. A missing key is an error with the key's
    name, never a fallback that hides a broken setup.
    Only the per-run inputs (`BENCH_CHECKOUT`, `BENCH_SAMPLE_ENV`) come
    from the process environment, and the driver derives each of them per
    invocation. The address a stack publishes is not an input at all:
    every stack picks a free host port itself and carries its own URL —
    the sample's `target_url` with that port — so nothing about it is
    remembered by the caller or shared between two stacks.
11. **Boundaries are linted, not remembered.** `src/core` and
    `src/controls` never import Inspect; nothing imports upward
    (`harness → controls → core`); no `..` imports. `uv run ruff check .`
    and `uv run lint-imports` both have to pass; the contracts live in
    `pyproject.toml` and `specs/modules.md` says why each exists. The root
    holds the driver, configuration and data; `src/` holds code only.

## Running one

```bash
cp bench.env.example bench.env  # once per checkout; settings.py reads only it
export BENCH_CHECKOUT=/abs/checkout

uv run python main.py task --manifest 3 \
    --profile react-deepseek-flash-41-high      # prints run: <id>
uv run python main.py score --manifest 3 --run <id> \
    --score-profile judge-claude-haiku-5.5-high
```

`--profile` is required and names a `solve_profiles` entry of
`tasks-config.yaml`: the agent, its
version, the wire model it asks for, the `answer_model` that answers, the
variables that provider reads, the reasoning effort, the model args and
the `compaction` the native agent may carry (`none`, or `CompactionAuto`),
the answerer's `context_window` in tokens and the `compaction_threshold`
fraction of it at which it compacts. A CLI manages its own context, so a
CLI profile says `none` to all three; react must declare its window,
because Inspect would otherwise guess it and fall back to 128,000. An
overflow react does not compact fails the solve as an `error`, never a
quiet end that scores a half-done tree. Every key is required. A new run
setup is a new profile, not an edit to an old one: the record keeps the
profile's name and what it resolved to.
`answer_model` is the only thing a score is attributed to: the agent's
model name is just the format of its request. `--score-profile` is
required on `score`, and names a `score_profiles` entry:
the model that judges the spans, the variables its provider reads, its
effort, its args and its output budget. A trace verdict is attributed to
that judge, so keep it fixed across the runs you compare.

`task` only solves: one agent in its own workspace, and
`out/solves/<run id>/` keeps the diff and a record of what ran, the
pinned commit and a digest of the tree included — never the tree.
`python main.py score --manifest N --run ID --score-profile NAME` is a
separate step: it cuts the record's commit from `BENCH_CHECKOUT` (the
sample's repository, as for `task`), applies the diff, refuses a tree
whose digest is not the record's, and every scorer assigned to the
manifest grades that tree, whenever it is run and as often as wanted,
without paying for the agent. The record keeps the sample and the name of
the manifest it was solved for, and `score` refuses a manifest whose
sample or name differ: an id can be retired and reused, a name is the
task. A record with no manifest (a no-op or broken fixture) is graded by
any manifest of its sample. The diff is what git would commit: build
output the agent left in its checkout is not part of the run, and never
reaches the image a score builds. The tree is rebuilt under
`out/scratch/<run>-*/` (`settings.SCRATCH`), never the system's
temporary directory, and removed after the score.

A pin carries no `.dockerignore`: in a legacy project it reads as
somebody's container. The bench keeps it instead, as
`Containerfile.dockerignore` beside the sample's one `Containerfile` in
`samples/<sample>/env/`; BuildKit reads it in place of the context's
own, so what reaches an image is the bench's choice, not the agent's.
That one Containerfile builds both images, as targets of one multi-stage
file: `app` for the scoring stack (`compose.yaml`) and `toolbox` for the
solve sandbox (`solve.yaml`), so they share one ignore and every layer
they have in common.

`python main.py capture --manifest N [--case ID]` freezes a case's golden
from the pinned tree: one stack per case, the flow played once, the rows
snapshotted before and after, written to `expect.json` beside the
`flow.py` that drove it, and the spans of that same run, condensed, to
`trace.json` — the base `trace_similarity` compares against. It reads `BENCH_CHECKOUT` (the sample's
repository, as `task` does) and, like scoring, gives each case's stack a
free port of its own.

A manifest's `scope.defects` are cases that pin a bug of the pristine
app. They are never gated and never in `scope.cases`: `score` grades
them in a second log, against their own `expect.json`, and `report`
classes each as `preserved` (the tree kept the bug) or `changed` (it
did not; how well it was fixed is not asked). `capture --case ID`
freezes a defect case's golden when
it is named. Coverage and mutation read `scope.cases` only. A share of
defects is quoted only with several per sample, of different kinds.

There is no Makefile and nothing is built: `main.py` is the whole command
line (`task`, `score`, `capture`, `coverage`, `mutation`, `report`,
`manifests`) and also the
file Inspect loads (`inspect eval main.py@<task type>`). Scoring prints its progress as
`[stack]` lines; a first build of a sample is minutes long.

## Reading a run

Inspect writes every phase to `settings.LOGS` (`out/evals/`), so its
viewer has to be pointed there — the default `./logs` holds nothing and
shows an empty list:

```bash
uv run inspect view --log-dir out/evals        # UI, one row per phase
uv run inspect log out/evals/<file>.eval       # one log, to the terminal
```

One log is one phase, so a run is two rows: the solve, then the score.
Their task args carry `manifest_id`, `phase`, `run` and `profile`; the
eval metadata carries the manifest's `name`, `sample` and `version`, plus
`run` and `solve_profile` on a score — and `attempt`, the id that tells
two scores of one run apart. The viewer is read-only over the log: the
score it shows is the one written last, so re-run `score` rather than
expect the number to refresh.

To compare solvers, `python main.py report --sample SLUG` writes
`out/reports/<SLUG>/` (`settings.REPORTS`): `solves.csv` (one row per
solve and manifest: gates, cases passed, solve time, turns, tokens, diff
size), `cases.csv` (every case's verdict), `profiles.csv` (per manifest
and profile), `gate.png`, and each cost as a violin and as a box,
`<cost>-violin.png` and `<cost>-box.png`; a figure draws only solves
that passed or failed. `matrix-solve-time.png` and
`matrix-output-tokens.png` (with `matrix.csv`) set each profile against
each other: row over column, the ratio of their median costs over passed
solves, a geometric mean across the tasks both passed.
`tasks/<manifest>/` holds the same CSVs and figures for each task. The
sample level draws `solve-time` and `output-tokens`; `diff-lines` is
drawn per task only, because a diff's size is set by what the task asks.
Each case's verdict is its latest, scorer by scorer, at the highest
manifest version it was scored on, whichever judge gave it: a score of
one scorer or a few cases refines the full one instead of hiding it. The
judge and the version are columns, not filters; which runs are
comparable is the reader's call. A case never graded is `missing` and
one in error is `error`; neither counts as a pass or a fail.

## Running side by side

Two solves of one sample, two scores of one run, or a score next to
a capture can share a host:

- a solve sandbox is its own compose project, with its own database; its
  checkout is mounted from a temporary directory outside the repository and
  removed after Inspect finishes;
- a scoring or capture stack is its own compose project, on a free host
  port it picks itself (`stack.Stack.base_url`), retried
  `STACK_PORT_ATTEMPTS` times if another process takes it first. The
  goldens do not depend on it: parity normalizes the base URL out and the
  span condenser erases hosts;
- inside a scoring stack the app listens on that same port number: compose
  maps `${APP_HTTP_PORT}:${APP_HTTP_PORT}` and the entrypoint writes it
  into the server's connector. A self-call to the address the browser used
  (the `Host` header, `getServerPort()`) is a fair design under today's
  work order ("from configuration or the request"). Once the backend must
  run as its own deployment, it no longer is (`ROADMAP.md`, item 0);
  with 8080 inside and a free port outside it hit a port
  nothing listened on, and failed only when graded. It cannot be caught in
  the solve sandbox instead (a `proxyPort` there was tried and dropped):
  the agent tests from inside the container, where every address it uses
  is one the app can reach. Nor by a no-op score: a pristine tree never
  calls itself. `Stack.up` refuses a stack whose resolved compose maps the
  published port anywhere else, or whose healthcheck does not probe it —
  the healthcheck, run inside, is what proves the app listens there;
- `STACK_MAX_LIVE` caps the stacks up on the host, every process
  together, with one `flock` slot each under `out/locks/`; a case that
  finds them all taken waits, inside its manifest's score budget;
- the build is serialized host-wide by one more `flock`,
  `out/locks/build.lock`: two stacks of one sample build the SAME image
  tag, and concurrent builds of one tag race — one `compose up --build`
  fails while the other holds the build. The lock covers the build and
  the creation of the containers (`up --no-start --build`), not the
  start: waiting for the database to turn healthy happens outside it, so
  stacks boot side by side. Builds of different samples queue behind it
  too, which costs minutes only on a cold cache;
- one score replays `SCORE_MAX_SAMPLES` cases at once;
- the driver finds each `inspect eval`'s log by an `attempt` id it writes
  to the log's eval metadata, never by run and phase, which every score of
  one run shares.

Still one at a time: a `score` of a run whose solve has not finished.
`task` always mints a fresh run id, so two solves never share a
workspace.

## Traces

Every stack runs the app under the OpenTelemetry Java agent, configured only
through `OTEL_*` in the sample's `.env`; a collector writes the spans to
`/traces/traces.jsonl`. Read them while the stack is up, with
`docker compose cp collector:/traces/traces.jsonl <dest>`; they flush a few
seconds after a request. The score phase's solver (`src/harness/replay.py`)
plays each case once and keeps its spans in `out/traces/<slug>/`; every
scorer judges that one run. `trace_similarity` condenses them to a request
tree (`src/core/traces/spans.py`), fails a tree with no loopback
hop outright, and otherwise asks the score profile's judge whether the
in-scope work now runs behind an HTTP call to the app itself, against the
case's `trace.json`. A case without a `trace.json` is an error, not a pass:
capture it first. Changing how spans are condensed means capturing every
base again.

In a Containerfile, add new layers **last**: one above the Maven layer
invalidates its cache and costs a long, silent download.

## Comments 
Default to none. Most code needs no comment, and a stale one costs more than a
missing one — it is read as current and believed.

A comment earns its place only if it says something **the code cannot say and
these docs do not already say**: a measured number behind a threshold, an
external quirk (HTTP Archive tags Next.js and GSAP under one raw category), a
failure mode a real bug taught, or a non-obvious constraint binding two distant
places together.


## Before a score is quoted

- The manifest has a mutation report in `samples/<sample>/mutation/` with
  at least 80% of its non-equivalent slice mutants killed. A pass on
  cases of unmeasured power says nothing; measure the cases before
  spending a solve or a score on them.
  `score` enforces it for task types with `mutation_gate`
  (`src/controls/README.md`); `oneshot_decoupling` has no slice to
  mutate, so its cases stay unmeasured and its scores say so.
- On a no-op run parity must be green. If it is red, the source or the
   environment is wrong and no score on it means anything.
- read the trace: what the agent actually read, and whether any path left its
  checkout. A run that found the goldens is not a score, it is a leak.
- a scorer that returns `error` did not measure. Never average it with a pass.
- a pass is a boundary inside one app, not front and back deployable
  apart. Every subject-flow solve read so far forwards the session cookie,
  and the one probed apart (`0808492b`) got a 401 from its backend. Do not
  quote a pass as separable
  until the split scorer exists (`ROADMAP.md`, item 0).
