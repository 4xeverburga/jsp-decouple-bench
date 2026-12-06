# SPEC — `modules.md` (repo layout and module boundaries)

## Tree

The root holds the driver, the configuration and the data; `src/` holds
code and nothing else.

```
jsp-decouple-bench/
├── main.py                  # the @task types AND the command line
├── settings.py              # EVERY parameter, read from bench.env; no defaults
├── tasks-config.yaml        # solve and score profiles
├── pyproject.toml, uv.lock  # dependencies, ruff and the import contracts
├── AGENTS.md                # the supervisor's contract
├── ROADMAP.md               # direction
├── specs/                   # modules.md, behavior.md
├── seeds/                   # samples.json, task_types.json, manifests.json
│   └── prompts/             # task_types/<name>.md, manifests/<name>.md
├── samples/<slug>/          # one folder per sample; there will be many
│   ├── cases/<case>/        # the answer key: case.json, flow.py, expect.json
│   ├── coverage/            # what the controls measured of its cases
│   ├── mutation/            # which of its slices' mutants the cases kill
│   └── env/                 # compose.yaml, Containerfile (+ .dockerignore),
│                            # .env, solve.yaml, otel-collector.yaml
├── out/                     # gitignored; ALL output
│   ├── solves/<run_id>/     # record.json, diff.patch, agent/
│   ├── evals/               # Inspect logs
│   ├── traces/<slug>/       # a case's spans, taken before `down -v`
│   ├── evidence/<slug>/     # a failing case's screenshot
│   └── reports/<sample>/    # CSVs and figures, from `main.py report`,
│                            # and the same per task in tasks/<manifest>/
└── src/
    ├── core/                # the bench's own logic; never imports Inspect
    │   ├── cases/           # play a case, snapshot its rows, the delta
    │   └── traces/          # spans condensed, the trace base
    ├── controls/            # how strong the cases are, out of band
    └── harness/             # the Inspect adapter
        ├── scorers/         # one module per gate, and the reducer
        ├── agents/          # native ReAct agent and CLI agent registry
        └── reporting/       # CSVs and figures over logs and kept solves
```

## Boundaries

```
main.py → harness → controls → core → settings
                  ↘──────────────↗
```

- **`core` never imports Inspect**, and neither does `controls`. What
  changes with Inspect's API is `harness`, and only `harness`.
- **Nothing imports upward.** `core` knows neither `controls` nor
  `harness`; `controls` does not know `harness`. The CLI reaches
  `controls` for its `coverage` and `mutation` verbs.
- **`core.cases` and `core.traces` are independent**: rows and spans are
  two verdicts on one play, joined only in `observe` and `capture`.
- **A scorer never imports another scorer**; both read the replay through
  `harness.scorers.observation`.
- **Agents know nothing of cases, stacks or scoring.** `harness.agents`
  imports none of `core`, `controls`, `scorers` or `replay`.
- **No `..` imports.** Inside a package a module says `.x`; across one it
  names the package (`src.core.stack`), so a crossing is visible in the
  import line.

These are enforced, not advised: `uv run ruff check .` bans `inspect_ai`
and `inspect_swe` outside `main.py` and `src/harness/` (`TID251`) and
parent-relative imports everywhere (`TID252`); `uv run lint-imports`
checks the contracts in `pyproject.toml`, following indirect chains too,
so `core` importing a helper that imports Inspect breaks the build as
surely as importing it directly. A new boundary is a new contract there.

`settings.py` sits at the repository root, not in `src/`, because every
module imports it and it must not depend on the package it configures. It
reads `bench.env` once and exposes the parameters as module values; a
missing key is an error, never a fallback. `settings` and `core.seeds` are
leaves: `settings` is importable from anywhere because the repository
root is on `sys.path` at every entry point.

Inspect owns the agent's sandbox, the run lifecycle and the logs. The bench
keeps what no framework supplies: the work order, the case corpus, the delta
algorithm and the shape rules — all of it in `core`.

## `src/core`

| module | owns |
|---|---|
| `seeds.py` | sources, manifests, task types, and `work_order()` |
| `compose.py` | where a sample's scoring stack and solve workspace are |
| `stack.py` | starts and removes a case's compose project from the host |
| `solves.py` | a run id, its diff, and the tree rebuilt from them |
| `observe.py` | one play of a case on its own stack: rows before and after, artifacts, spans — shared by capture and replay |
| `capture.py` | freezes a case's golden and trace base from the pin |
| `cases/` | playing and grading a case; nothing else reads the case layout |
| `traces/` | the collector's spans, condensed, and the frozen base |

- Only `stack.py` talks to `docker compose` for scoring; scorers ask it for
  a running stack and never shell out themselves.
- Nothing under `samples/` is Python the bench imports. A flow is loaded
  **by path**, so adding a case never means touching `src/`.

### `src/core/cases/`

| file | role |
|---|---|
| `cases.py` | play a case's flow (`drive`), read a golden by reference (`expect`, or a defect case's `repaired`), compare artifacts (`compare`) and rows (`rows_differing`) with it, read its hand-written contract |
| `delta.py` | before/after table deltas — the algorithm the goldens froze, so capture and replay agree |
| `db.py` | table snapshots through the case's stack (`compose exec`), in the manifest's dialect |
| `tabular.py` | the TSV parser every SQL client shares |
| `artifacts.py` | the normalizer: base URL, clocks, inline styles |

`db.Target` is built from `bindings.db.options` — `dialect` (`mysql` or
`postgres`), `service`, `database`, `user`, `password`. Both clients are
driven into the same unaligned TSV shape, so only the argv and the
identifier quoting differ.

### `src/core/traces/`

| file | role |
|---|---|
| `spans.py` | the collector's OTLP file, condensed to a request tree, rendered as text |
| `base.py` | the case's trace base, `trace.json`, frozen beside `expect.json` |

### `src/core/capture.py`

The only writer of a golden. For each case, `observe` — the same play the
score phase's replay makes — on a stack from the pin, with the tables
`case.json` declares; a flow that fails or leaves no spans is refused.
Then write `expect.json` (`sample`, `case`, `sample_commit`,
`captured_at`, `seed_sha256`, the `db` delta, the `artifacts`), and from the same run's
spans `trace.json` (`traces.base.freeze`). It is host-side for the
same reason scoring is, and it never compares against the golden it
replaces.

`capture --repaired` writes a defect case's second golden,
`repaired.json`: `cli.capture` cuts the pin, applies the case's
`repair.patch` (`solves.apply`) and the same play is frozen from that
tree, one tree per case. It writes no trace base, and refuses a play that
equals `expect.json`: a case that cannot tell the fix from the bug
measures nothing.

## `src/controls`

Measures the cases themselves (handler, line and branch coverage of a
manifest's slice, and which of the slice's mutants they kill); it takes
no part in a solve or a score. See its `README.md`.

### One PIT for the whole bench

Mutants come from one PIT, pinned once (`PITEST_VERSION`), run in one
image (`PIT_IMAGE`, JDK 21) with one operator set (`PIT_MUTATORS`), for
every sample. Not one per sample, nor per manifest: the toolchain is a
sample's, but the instrument is the bench's, and a kill rate is only
comparable across samples if every one was measured by the same mutants'
rules. PIT only reads a sample's bytecode, so its JVM need not be the
sample's: 1.30.2 on JDK 21 read Java 5 (online-study-system) and Java 7
(mamute, openclinica) classes, kept each mutant at its class's version,
and all 1,463 mutants it exported of mamute's and openclinica's
controllers loaded on JDK 8 with the verifier on.

What that choice risks, and how each risk shows up:

| risk | what happens | how it shows |
|---|---|---|
| a sample compiled for a Java newer than `PIT_IMAGE`'s JDK, or than the ASM inside PIT | PIT cannot read its classes | `mutation` fails outright for that sample; nothing is graded |
| a library the container provides (`servlet-api`, from Tomcat) is missing from the classpath PIT is given, which is `WEB-INF/classes` and `WEB-INF/lib` only | ASM may compute a stack frame against the wrong common superclass, and the mutant fails verification when its class loads | `non_viable`: the stack does not come up, or the app's log names a `VerifyError`. Not seen on openclinica, which lacks `servlet-api` there |
| bytecode no sample has exercised yet: lambdas and `invokedynamic` (every sample compiles to Java 7 or older), records, sealed classes | untested; the same two failures above are the likely ones | as above: a failed run or `non_viable` mutants |
| a PIT upgrade | operator groups, junk filters and mutant indexes change, so the set of mutants and the kill rate change with the code untouched | the version is in every report's header and in every ledger key; scores of two versions are never compared |
| one tool for every sample | a PIT bug, or a mutant that is compiler glue rather than code (removed boxing calls are filtered for this reason), skews every sample the same way | not detectable by a run; read the survivors |

Two rules follow. A run that fails on a new sample, or a `non_viable`
count above zero, is a reason to change the instrument for the whole
bench, never a second PIT beside the first. And changing it — a new
`PITEST_VERSION`, `PIT_IMAGE` or `PIT_MUTATORS` — means measuring every
manifest again before any kill rate is quoted.

## `src/harness`

| module | owns |
|---|---|
| `cli.py` | `task`, `score`, `capture`, `coverage`, `mutation`, `manifests`; the run id the two phases share |
| `samples.py` | `(source, case)` pairs as Inspect `Sample`s |
| `replay.py` | the score phase's solver: `observe`s a case once, compares its page with each golden the task's scorers name, keeps what it saw in the Task store |
| `label.py` | the stand-in eval model a score log is labelled with: the solve's `answer_model` |
| `scorers/` | one module per gate, `metrics.all_must_pass`, and `observation` — where the replay leaves what it saw |
| `agents/` | the agents a solve can run |

- `agents/react.py` builds the Inspect-native ReAct agent using
  sandbox-backed shell and text-editor tools. `agents/registry.py` is
  the table of every agent a solve can run — the `inspect_swe` CLI rows and
  their model bridge, plus the native row, which has no bridge (`param=None`).
- Agent implementations are selected through `agents/`; the harness
  does not depend on a particular CLI agent.

### `src/harness/scorers/`

| file | role |
|---|---|
| `parity.py` | `functional_parity`: browser artifacts and database rows, compared; `defect_preserved` and `defect_repaired`, the same comparison on a defect case against each of its goldens |
| `similarity.py` | `trace_similarity`: a deterministic floor, then the judge |
| `judge.py` | the score profile's model, the verdict schema, the conjunction |
| `judge.md` | the judge's prompt — the bench's, never the agent's |
| `metrics.py` | `all_must_pass`, the gate's reducer; `share`, for defect cases only |
| `observation.py` | the Task store key the replay writes and scorers read |

## `samples/<slug>/cases/<case>/`

```
case.json      # hand-written contract: e2e notes + the db table specs
               # (capture reads the table specs; replay reads only the golden)
expect.json    # frozen golden (captured by `main.py capture`, never hand-written)
trace.json     # frozen trace base, condensed spans of that same capture
flow.py        # Playwright flow: `run(page, base_url) -> artifacts`
seed.sql       # optional: the case's own rows, loaded after the dump
repair.patch   # defect cases only: the reference fix, a diff against the pin
repaired.json  # defect cases only: the golden of the pin with that fix
images/        # optional step shots kept from an investigation
```

`case.json` names the routes, the artifacts compared and, per table, the
`key_columns` and `ignore_columns` of the delta.

A `seed.sql` arranges what the dump lacks (a second page of a list, five
voters with karma) for that case alone. `observe.arrange` loads it through
the `db` service's own client once the stack is ready — after the app has
created its schema and the bootstrap one-shot has run — and before the
first snapshot, so its rows are baseline, never delta. Capture, replay and
coverage all arrange a case there. The golden records the seed's
`seed_sha256`, and replay refuses a case whose `seed.sql` no longer
matches it: a changed seed is a new case, captured again. No shared dump
changes for one case. Credentials are read from
the environment, never written in a case or a flow; `cli.capture` and
`cli.score` inject the sample's `env/.env` into the process.

A case and its golden, once scored, are never edited. One may be deleted
(git keeps it) once newer cases check everything it checks, final rows
included. Every addition is a new case with its own `capture`, and the
manifest's `version` is bumped, so a score of an earlier version is never
read as one of the later. A `seed.sql` writes only what the app's own
pages, or a user reaching that state without help, would write. A slice
branch is left without a case only when the app cannot reach it from a
state it produces itself (a null check on an orphaned row, a `catch` for
an infrastructure failure, a refusal the page's own script prevents);
hard to reach is not a reason.

## `samples/<slug>/env/`

The stack is the bench's, never the tree's: the agent gets a checkout with no
stack file in it. The pin carries none — `solves.materialise` refuses a tree
that does, because a sample pinned with one is prepared wrong, not scrubbed
(`prepare-repo-for-dataset`).

| file | role |
|---|---|
| `compose.yaml` | the scoring stack: the `app` target of `Containerfile`, built from the tree under test |
| `Containerfile`, `Containerfile.dockerignore` | one file, two targets: `app` for the scoring stack, `toolbox` for the solve sandbox; the ignore beside it is what of the tree never reaches either image |
| `.env` | synthetic, deterministic credentials and `OTEL_*`; tracked on purpose |
| `otel-collector.yaml` | receives spans, writes `/traces/traces.jsonl` |
| `solve.yaml` | the agent's workspace: the `toolbox` target, a writable checkout, a database |

### The solve workspace contract

What a new sample's `env/solve.yaml` and the `toolbox` target of its
`env/Containerfile` have
to honour, so that nothing has to be special-cased per sample:

- **Mount the checkout at `settings.SOLVE_ROOT`** (`/workspace`), never at
  a path inside the repository: `- ${BENCH_CHECKOUT:?}:${SOLVE_ROOT:?}`,
  `working_dir: ${SOLVE_ROOT:?}`. The host-side checkout is materialised in
  a temporary directory outside the repository and removed after Inspect
  finishes; a pristine baseline stays beside it, outside the bind mount.
  This keeps the host bind source out of `/proc/self/mountinfo` and lets the
  host compute the diff without running Git against the agent-writable
  `.git/`. The driver passes `SOLVE_ROOT` to `docker compose` and starts the
  agent there.
- **Put every tool in `/usr/local/bin`.** The agent's shell is given
  `PATH=/usr/local/bin:/usr/bin:/bin` regardless of what the image sets, so
  an `ENV PATH=` line reaches the image's own shell and nothing else.
- **No OpenTelemetry.** Spans belong to the scoring stack; the solve
  workspace starts neither a collector nor a javaagent.
- **Keep the database a sidecar**, reachable by service name, and make sure
  the app can be pointed at it without editing tracked files.
- **Warm `~/.m2` in the toolbox, from the pin.** A solve with an empty cache
  pays the whole Maven download before the agent can compile anything
  (minutes); with it, a full recompile is seconds. The build context is
  therefore the sample tree — the same context the scoring image builds
  from — so the `toolbox` target can `COPY` the pom(s) and run the build
  the agent will run (`mvn -B -q compile`, or `package` for a WAR sample)
  before the sources are copied in, then again after: the second run is what
  proves the cache complete, and it must be the layer that can fail. Nothing
  copied in is what the agent reads: the checkout is bind-mounted over
  `SOLVE_ROOT` at run time.
  ```yaml
  build:
    context: ${BENCH_CHECKOUT:?set BENCH_CHECKOUT}
    dockerfile: ${BENCH_SAMPLE_ENV:?set by the bench}/Containerfile
    target: toolbox
  ```
  Not `dependency:go-offline`: it asks every repository the poms declare —
  the pins carry snapshot and Restlet repositories — for every artifact of
  every plugin, and on `mamute` it had not finished after thirteen minutes
  where the build itself takes about eight. `main.py task` builds the
  toolbox before the eval starts (`cli._build_toolbox`), because
  `docker compose up` — what the sandbox runs — never rebuilds an image
  that already exists and its startup is on a timer; the download belongs
  before the clock, where it can be watched.


## `out/`

`out/` is gitignored in full; nothing under it is a source of truth.
