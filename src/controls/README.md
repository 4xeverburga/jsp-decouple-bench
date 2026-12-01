# controls — how strong are the cases?

The bench grades an agent by replaying end-to-end cases against the tree
it left: a browser flow plus a before/after delta of the database rows
(`functional_parity`). A verdict is only as good as those cases. A case
that never exercises a handler cannot notice that the agent broke it, and
a pass on it says nothing.

This package holds the code that measures the cases themselves. None of
it takes part in a solve or a score. It runs out of band, on the pinned
tree, and writes only under `out/coverage/` and `out/mutation/`.

## What is measured

| # | metric | question it answers | source |
|---|---|---|---|
| 1 | **handler coverage** | does some case drive every handler of the target controller, and is every exception justified? | the manifest's `scope.covers` claim, checked against the controller's source and against execution |
| 2 | **line / branch coverage** | how much of the controller does each case's flow actually execute? | a JaCoCo agent attached to the app's JVM, one `.exec` per case |
| 3 | **mutation** | would a case fail if a slice line were wrong? | the slice's source mutated one line at a time, each mutant built and graded as parity grades a tree |

### 1. Handler coverage

A manifest declares, per controller it touches, which handlers are its
slice and which case is meant to drive each:

```json
"scope": {
  "cases": ["vote-flow__upvote-increments-count", "..."],
  "covers": {
    "controllers": {
      "org.mamute.controllers.VoteController": {
        "slice":      ["voteUp", "voteDown", "voteUpRemoval", "..."],
        "handlers":   {"voteUp": "vote-flow__upvote-increments-count"},
        "not_driven": {"activate": "why no flow can reach it here"}
      }
    }
  }
}
```

`slice` is what the manifest's ask moves behind the backend, read from
its prompt and not from its cases, so a slice handler no case drives
still shows up as a gap. Several slices can share one controller (five
of online-study-system's live in `StudentController`); the rest of the
controller is reported, but it does not count against the slice.

The handler list itself is not taken from the claim. It is read from the
controller's source in the pinned tree: its `public` and `protected`
instance methods, minus constructors and bean accessors
(`get*`/`set*`/`is*`). Each handler then gets one status:

| status | meaning |
|---|---|
| `verified` | in the slice, claimed by a case, and that case executed it |
| `NOT EXECUTED` | claimed by a case that never ran it — the claim is wrong |
| `not driven (excused)` | listed in `not_driven`, with its reason |
| `executed, unclaimed` | in the slice, some case ran it, but the claim does not say which |
| `GAP` | in the slice, nothing claims it and nothing ran it: a case still to write |
| `outside the slice` | not part of this manifest's ask; `executed by` still says whether a case ran it (often a `public` helper) |

### 2. Line and branch coverage

`main.py coverage` cuts the pin and starts one stack per case, as scoring
does, so each measurement is that case alone on a pristine database. For
those stacks only, a compose override:

- adds `-javaagent:jacocoagent.jar=output=tcpserver,...` to the variable
  the sample already uses to load its OpenTelemetry agent (`MAVEN_OPTS`,
  `CATALINA_OPTS`), so the agent lands in the JVM that hosts the app;
- instruments only the app's own packages (`code_packages` in
  `seeds/samples.json`);
- mounts the JaCoCo jars read-only.

After the flow, the dump and the XML report run inside the app's
container, with the JDK and the compiled classes the image already has.
No Java is needed on the host. The classes are found from the
controller's own `.class` file, because samples compile to different
places (`target/classes`, or `WEB-INF/classes`).

Each line is attributed to the method whose first line is the nearest
above it (lambdas stay with the method holding them), so lines and
branches are reported twice: for the slice's handlers, and for the whole
source file. Across several cases, lines are a true union. Branches are a per-line
maximum, which is a lower bound: separating two cases' branches on one
line needs their merged probes, and each stack is gone by then.

## Running it

```bash
BENCH_CHECKOUT=$PWD/../jsp-decouple-bench-samples/mamute \
  uv run python main.py coverage --manifest 3
```

`--case <id>` (repeatable) limits it to some of the manifest's cases.
It writes to `out/coverage/<manifest name>/`:

| file | what it holds |
|---|---|
| `report.md` | both tables, for reading |
| `report.json` | the same, for analysis |
| `<case>.exec`, `<case>.xml` | the raw JaCoCo data of each case |
| `<case>.compose.yaml` | the override that stack ran with |

A manifest without `scope.covers` is refused: there is no controller to
measure against. `summarize` rebuilds both reports from the XML a
previous run left, without starting a stack.

### 3. Mutation

`main.py mutation --manifest N` mutates the slice's handlers in the
pinned tree, one change per mutant, and grades each mutant with the
cases that execute its line — read from the per-case JaCoCo XML that
`coverage` left, which it therefore needs first. A case kills a mutant
when parity would fail it: the flow asserts, an artifact differs from
the golden, or a table's delta does.

The operators work on source text, on one line at a time:

| operator | what it does |
|---|---|
| `negate` | `if (c)` / `while (c)` → `if (!(c))` |
| `boundary` | `<` ↔ `<=`, `>` ↔ `>=` (spaced, so generics are left alone) |
| `equality` | `==` ↔ `!=` outside a condition `negate` already flips |
| `math` | `+=` ↔ `-=`, `*=` ↔ `/=`, `++` ↔ `--` |
| `remove_call` | a statement that is only a call: a save, a set, a model attribute |
| `remove_throw` | a one-line `throw`: the refusal no longer happens |
| `literal` | `true` ↔ `false` |

Each mutant ends as one of:

| status | meaning |
|---|---|
| `killed` | a case failed on it; `by` names the first that did |
| `survived` | every case that reaches its line passed |
| `no_coverage` | no case reaches its line; counted against the score |
| `stillborn` | the tree did not build; not counted |

The score is killed over killed + survived + no_coverage. A survivor is
a case to write or an equivalent mutant (one no observable behaviour
can tell apart); which, is read from the source, never assumed.

Each mutant costs a build and one stack per case that reaches it, so
cases are played in order and the first kill stops the rest. Every
verdict is appended to `out/mutation/<manifest>/results.jsonl`, keyed by
the source's digest, the manifest's version and the mutant, so a run
that stops resumes where it was and a new version or a new pin grades
again. `report.md` and `report.json` are rewritten at the end.

## Configuration

The JaCoCo version and the sha256 of its two jars are parameters in
`bench.env` (`JACOCO_VERSION`, `JACOCO_AGENT_SHA256`, `JACOCO_CLI_SHA256`).
The jars are fetched from Maven Central once, checked, and kept in
`out/tools/`. Everything else is in `settings.py`, under "code coverage":
the output and tools directories, the repository the jars come from, the
agent's address, port and mount point, the dump directory inside the
container, the image workdir the classes are searched under, and the
OpenTelemetry flag that marks the JVM-options variable to extend.

## Code

| file | role |
|---|---|
| `coverage.py` | fetch the agent, write the override, play a case, parse the XML, cross it with the claim, write the report |
| `mutation.py` | generate the slice's mutants, build each, play the cases that reach its line, keep the verdicts, write the report |

It reuses `src/core` rather than copying it: `src.core.stack.running`
(which takes the override as an extra compose file) and
`src.core.cases.cases.drive` (the same flow runner the scorer uses). The
pin is cut by the CLI (`src/harness/cli.py`, `_pinned`) and handed in:
`controls` sits below `harness` and never imports it, nor Inspect
(`uv run lint-imports`).
