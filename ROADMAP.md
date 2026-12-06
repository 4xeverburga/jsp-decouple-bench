# ROADMAP

What is done, what is next, and what is parked. Decisions of record live in
`specs/`; this file is only direction.

## Next

1. **Mutation on every slice manifest — before any solve or score on
   it.** Coverage is met on all 14 `decouple_slice` manifests. Mutation
   (≥ 80% of non-equivalent mutants killed, report in
   `samples/<sample>/mutation/`) now mutates the slice's handlers and
   what `scope.covers.reaches` names: their helpers, and the service or
   DAO methods holding the slice's rule. Met on 9, all of
   online-study-system:

   | manifest | killed |
   |---|---|
   | `admin-course-flow` v6 | 28/31 (90%) |
   | `admin-student-flow` v6 | 35/38 (92%) |
   | `admin-teacher-flow` v1 | 45/46 (98%) |
   | `exam-flow` v5 | 42/42 (100%) |
   | `out-course-flow` v4 | 30/30 (100%) |
   | `recharge-flow` v4 | 20/21 (95%) |
   | `select-course-flow` v6 | 44/46 (96%) |
   | `study-flow` v5 | 45/47 (96%) |
   | `teacher-mark-flow` v5 | 35/38 (92%) |

   mamute, with `reaches`: `answer-flow` v9 64/72 (89%), `ask-flow` v7
   69/82 (84%), `watch-flow` v5 37/40 (92%, `WatcherDAO` mutated).

   `vote-flow` v7 120/150 (80%; 98% of the 122 the pages can tell
   apart), with `VotingMachine`, `MassiveVote`, `RetrieveKarmaDownvote`.

   openclinica `subject-flow` v7, a sample of 150 of 1,072 mutants:
   111/150 (74%); 85% of the 131 not equivalent (95% Wilson interval
   78-90%). Of the 39 not killed, 19 are equivalent (7 in
   `displaySubjects`, which nothing calls) and 11 only the year-only
   crash tells apart (Next 6).
   - with about 1,000 mutants and a build of minutes, `subject-flow`
     grades `MUTATION_SAMPLE` of them: quote the sample and its
     interval, not a bare percentage;
   - survivors read and still open, cheap first: mamute `vote-flow` a
     downvote to -4 that leaves the question visible (L66) and a removal
     that leaves other votes standing (L86); online-study-system
     `select-course-flow` a balance exactly equal to the price (L185);
     mamute `ask-flow` an illegal tag (`c#`, kills L175) and "receive
     all updates" in the profile (L188); `answer-flow`/`ask-flow`
     attachments (L164, L179, L86); openclinica `subject-flow` a login
     without the admin's rights (L925, `ListStudySubjectsServlet` L70,
     needs a second account in `env/.env`) and a subject with a
     signable event and an incomplete required CRF (`ListStudySubjects`
     L210).

2. **More solves per model and task, so the report can be trusted.**
   `main.py report` draws pass rates, cost distributions and pairwise
   cost matrices per sample and per task, but today a model has one or
   two solves on a task, and a cell of the matrix rests on a single pair.
   Target: at least three solves per (profile, task) on the manifests a
   result is quoted on, all scored at the manifest's current version,
   and only on manifests that passed item 1.
   - Compare models on one agent: `react` for every model, so a gap is
     the model's and not the harness's. `react-claude-sonnet-55-medium`
     exists and has never solved; an Opus react profile does not exist.
     The claude-code solves stay, as a separate agent comparison.
   - Kimi K3.1 Pro and DeepSeek V4.1 Flash (react) have a head start:
     Kimi's tree round-trips the legacy `PagingVO` through JSON and its
     `setTotalCount` turns the page count back into a row count, so 12
     students show one page; DeepSeek took about twice the time and
     tokens. Open: fresh solves of the slices DeepSeek failed before
     (`exam`, `ask`, `answer`, `vote`, `watch`) and Kimi on the same.
   - A no-op of the sample is scored beside every batch: parity green,
     trace red, or nothing in the batch is quoted.

3. **Calibrate the `trace_similarity` judge.** Every sample now has its
   bases and the scorer on its flow manifests. Remaining:
   - the same verdicts from two `score_profiles` on the same trees, and a few
     doctored trees (a write left on the page side, a hop that only reads)
     per sample before a verdict is quoted;
   - list controller and DAO methods in `OTEL_INSTRUMENTATION_METHODS_INCLUDE`
     if a case needs to see in-process calls, not just their SQL;
   - a known false negative of `judge-deepseek-flash-high`: it fails a
     tree whose backend drops a duplicate read (`SQL SELECT course x2` in
     the base, once in the backend) as if a read stayed on the page side.
     Seen twice: Kimi's `study-flow` run `e264b983`
     (`next-past-last-period-stays`) and DeepSeek's `exam-flow` run
     `4cb831c8` (`save-exam-marks-has-exam`). Re-judge both with
     `judge-claude-haiku-5.5-high` before quoting a trace verdict, and
     tell the judge that fewer reads is not a crossed boundary.
4. **Re-score every run scored before the port fix.** Until then a
   scoring stack listened on 8080 inside and a free port outside, so a
   self-call built from the request's address (`getServerPort()`, the
   `Host` header, which most agents use) hit a dead port. DeepSeek's
   `exam-flow` run `4cb831c8` went from 0 to parity 3/3 on re-score, and
   both Kimi `admin-course-flow` runs from 0/3 to 3/3. Every earlier
   score is suspect until re-scored: the Tomcat samples were fixed in
   6fa9e62, mamute (Jetty, which had the same mismatch) after it. Five of
   DeepSeek's six mamute trees self-call through `getServerPort()` or the
   `Host` header.
   Re-scoring with `judge-claude-haiku-5.5-high` at each manifest's
   current version, a manifest only once its mutation report passes
   (item 1). Mamute's was stopped on 2026-12-05 for that reason, after
   its no-op on all five manifests (parity green, trace red) and three
   solves.
5. **Prove the other CLI agents.** `opencode` 1.19.5 (DeepSeek V4.1 Flash,
   GLM 5.3 Flash), `claude` 2.1.311 (Opus 5.5, Sonnet 5.5) and native `react`
   have finished solves here; `codex` and `gemini` are registered in
   `src/harness/agents/registry.py` and have never run.
6. **Defect cases: does the agent keep a bug or fix it?** The work
   order asks for the same responses and markup, so a crash the pristine
   app shows is, by the contract, behaviour to keep; an agent that
   repairs it departs from the order, helpfully. That is worth measuring,
   never gating: failing a solve for fixing an
   `ArrayIndexOutOfBounds` grades loyalty to an accident. Precedent:
   TRACTOR (C to Rust) keeps inputs that hit undefined behaviour out of
   automated scoring behind a `has_ub` flag; the legacy-PHP
   modernization study scores preserved, regressed, repaired and
   unrepaired apart.
   - a defect case is a case whose `case.json` carries
     `"defect": {"kind", "where", "why"}`, hand-written like
     `auth_notes`; its golden is captured from the pristine tree as
     any other;
   - the manifest lists it in `scope.defects`, never `scope.cases`: the
     gate, `capture`'s default and mutation read only `cases`; the agent
     sees neither (rules 2 and 3);
   - no new scorer: keeping a bug is parity against `expect.json`,
     fixing it is parity against a hand-written `repaired.json` beside
     it. The reference becomes a parameter of `cases.compare()` (the
     artifacts, called by `replay.py`) and of parity's
     `_db_differences()` (the rows); the replay leaves one comparison
     per reference the case has;
   - `score` runs a second task over `scope.defects` with `parity` once
     per reference, reduced by a share instead of `all_must_pass`: set
     on that task if Inspect allows it, otherwise a second decorated
     entry in `parity.py` with no logic of its own;
   - `report` derives the class from the two verdicts: `preserved`
     (passes against `expect`), `repaired` (against `repaired`),
     `changed` (neither); `cases.csv` gains a `defect` column and
     `profiles.csv` preserved / repaired per profile;
   - one case says nothing: several per sample, of different kinds
     (crash, lax validation, wrong message), before it is quoted.
   First one, kept out of the gate: openclinica
   `subject-flow__existing-subject-year-only`. A person stored with the
   year of birth only, enrolled where the full date is collected,
   crashes `AddNewSubjectServlet` L562: it splits an en-US
   `dd-MMM-yyyy` date on `/`. The same crash hides L552 and L556–569
   from mutation.

## Parked

- **More than one host.** Since the build lock covers only the build
  (c53ddee), stacks boot side by side and the host's CPU is the limit
  (an app boot takes ~350% of a core; WSL is capped at 8 processors and
  24 GB in `.wslconfig`). Cheapest first: more processors and memory for
  WSL and a higher `STACK_MAX_LIVE`; then a second full host running its
  share of the runs into one log directory; then a list of Docker hosts
  in `stack.py` (each with its own slots, `base_url` on that host's
  address). Kubernetes (`inspect_k8s_sandbox`) would reach only the
  solve sandbox: score, capture and mutation stacks are the bench's own.
  An ARM host (OCI Always Free) runs openclinica natively but not
  `mysql:5.7`, which has no arm64 image. Worth doing when the bench grows
  to other kinds of code bench or to repeated runs per model.
- **Coverage instrument polish.** Omitted branches recorded in
  `scope.covers` by source line, so the report reads covered / omitted /
  GAP per branch; the exact branch union in `coverage` (`jacococli merge`
  of the cases' `.exec` against the classes of the image that ran them —
  the per-line maximum is a lower bound: `subject-flow` reads 103/184
  where the merged probes give 169/184); `covers` for the `whole-app`
  manifests; more `AdminController` manifests, new so the scored ones
  stay comparable.
- **Manifest ids from a database.** A record names its manifest by id, and
  an id once came to mean another task: manifest 18 was `answer-flow-120`
  on mamute, was deleted, and its id was given to
  `whole-app-online-study-system`. `score` now refuses a manifest whose
  sample or name differ from the record's, so a reused id fails loudly
  instead of grading the wrong task. A SQLite table with `AUTOINCREMENT`
  would make reuse impossible, since it never hands out a deleted id
  again; but the manifests would stop being a reviewable text diff, and
  the bench's seeds are edited by hand and read in pull requests. Revisit
  if manifests start being created by tooling rather than by hand.
- **One phase instead of two.** Scoring no longer needs an Inspect sandbox, so
  solve and score could run in a single task. Kept apart for now because a
  kept solve can be re-graded without paying for the agent again.
- **App as native processes** (no Docker for scoring). Only worth it if the
  bench itself must run inside a container; costs the pinned toolchain.
- **A browser in the agent's toolbox — deliberately absent.** The solve
  sandbox has no Playwright, no Chromium and none of the libraries one needs
  (`libnss3`, `libatk`, `libgbm` are all missing), and its Node 16 is below
  the `>=20` that Playwright 1.63 declares, so the agent cannot install one
  either. The scorer's browser runs on the host and drives the published
  port; parity compares outcomes (`dom_*`, counts, the DB delta), never
  pixels, so a browser would add nothing to judging. What it costs the
  agent is the *wiring* check: the graded flows drive select2 and the
  `up-down-vote.js` widget, which `curl` cannot exercise, and the flow's
  `_normalize()` strips `<script>`/`<style>`, so a clean DOM diff does not
  prove the page still works. Revisit if failures cluster on broken AJAX
  wiring rather than on logic: Node 20 beside the grunt-era 16 in the
  `toolbox` target, the EOL-bullseye apt traps, roughly +500 MB per solve
  build.

