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
| 3 | **mutation** | would a case fail if a slice line were wrong? | PIT's mutants of the slice, each layered over the pristine image and graded as parity grades a tree |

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
    },
    "reaches": {
      "org.mamute.controllers.VoteController": ["tryToVoteVotable"],
      "org.mamute.model.vote.VotingMachine": ["register", "unRegister"]
    }
  }
}
```

`reaches` names the code the slice's handlers run that the ask moves
with them: the controller's own helpers they call (found by reading
their bodies, transitively), and the service or DAO methods where the
slice's rule lives when no other route uses them. It is required, `{}`
when there is none. It is not part of handler coverage, since no route
lands on it; it widens what mutation mutates. Without it, vote-flow's
mutants were the four one-line handlers, and the 409 of
`tryToVoteVotable` and the whole of `VotingMachine` went unmeasured.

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

`main.py mutation --manifest N` asks whether a case would fail if a slice
line were wrong. PIT makes the mutants; the bench grades them the way it
grades a tree, because PIT can only run JUnit tests in its own JVM and a
case is a browser flow and a row delta against an app in another one.

1. **Base.** The pinned tree is built once and its image tagged.
2. **Mutants.** The deployed `WEB-INF/classes` and `WEB-INF/lib` are
   copied out of that image, and PIT's command line, in its own image
   (`PIT_IMAGE`), mutates the manifest's controllers and reached classes with
   `PIT_MUTATORS` and exports each mutant's class (`+EXPORT`). PIT will
   not run without a test, so a placeholder that touches nothing is
   given: every mutant comes out unexercised, and is exported as is.
   Mutants outside the slice's methods and those `reaches` names are
   dropped, and so are removed
   boxing calls (`Integer::valueOf`), the compiler's glue rather than
   anyone's code; PIT already leaves logging calls alone.
3. **Grading.** Each mutant becomes a two-line image over the base: its
   class copied over every copy of the original, and into every WAR that
   holds one, so it works however the sample deploys. A compose override
   points the app's service at it, and each case whose coverage XML
   reached the mutant's line is played on its own stack, as parity plays
   it, until one fails. That case killed it.

| status | meaning |
|---|---|
| `killed` | a case failed on it; `by` names the first that did |
| `survived` | every case that reaches its line passed |
| `no_coverage` | no case reaches its line; counted against the score |
| `non_viable` | the stack did not come up, or the app's log shows the class did not load (`VerifyError`, …); not counted |

The score is killed over killed + survived + no_coverage. A survivor is
a case to write or an equivalent mutant (no observable behaviour tells
it apart); which, is read from the source, never assumed.

The report is committed as `samples/<sample>/mutation/<manifest>.md`
once its survivors are read, and its `Equivalent: unread` line is
replaced with the number of mutants that reading found equivalent.
`score` reads it for every task type with `mutation_gate` set
(`seeds/task_types.json`): it refuses a manifest whose report is
missing, of another version, still unread, or kills fewer than
`MUTATION_MIN_KILLED_PERCENT` of killed + survived + no_coverage minus
the equivalent ones. A mutant the page prevents or a fresh stack cannot
reach is not equivalent: it stays in the count.

One PIT serves every sample: it only reads their bytecode, so its JVM can
be newer than theirs. Measured with 1.30.2 on JDK 21: Java 5 and 7
classes of all three samples, and every exported mutant loaded on their
JDK 8 with the verifier on. A sample that breaks this shows up as
`non_viable`, not as kills. What a single PIT risks, and why it is still
one, is recorded in `specs/modules.md` ("One PIT for the whole bench").

A manifest with more slice mutants than `MUTATION_SAMPLE` grades that
many, the ones with the lowest digests, so every run picks the same.
Verdicts are appended to `out/mutation/<manifest>/results.jsonl`, keyed
by PIT's version, the mutant class's digest, the manifest's version and
the mutant, so an interrupted run resumes. `report.md` lists every mutant
that was not killed; `report.json` has them all.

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
| `mutation.py` | build the base, run PIT for the slice's mutants, layer each over the base, play the cases that reach its line, keep the verdicts, write the report |

It reuses `src/core` rather than copying it: `src.core.stack.running`
(which takes the override as an extra compose file) and
`src.core.cases.cases.drive` (the same flow runner the scorer uses). The
pin is cut by the CLI (`src/harness/cli.py`, `_pinned`) and handed in:
`controls` sits below `harness` and never imports it, nor Inspect
(`uv run lint-imports`).
