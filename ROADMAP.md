# ROADMAP

What is done, what is next, and what is parked. Decisions of record live in
`specs/`; this file is only direction.

## Next

0. **A deployable boundary: front and back as separate containers.**
   This is what a decoupling is for. It was the bench's first gate
   (`independent_frontend`, 79074e7, then `network_isolation`: `front`
   shares no network with `db`), and it was retired in 58773bd when the
   stack left the agent's tree, because no compose was left to read.
   `trace_similarity` took its place but checks a weaker property: the
   in-scope SQL runs under an HTTP call to the app itself. Spans do not
   show `HttpSession`, so a backend that reads the user, the study or
   the flow's state from the page side's session passes. In a98568d the
   work order became "inside the same app", with the address "from
   configuration or the request".
   Every subject-flow solve read so far, 3 Haiku and 3 Opus, forwards
   `JSESSIONID`, and the backend resolves the caller from that shared
   session. Probe on Opus `0808492b`: the same image as `front` and
   `back` (two Tomcats, one database), with the front's backend URL
   pointed at `back`. 4 of 4 cases failed: on the first call, the
   backend answered 401 to the forwarded cookie. With the front calling
   itself, the same tree passed 2 of 2. A pass today shows a
   boundary inside one process, not a split.
   Decided: the modernization standardizes on JWT. After login, the
   page side forwards the user as a signed token (HS256, key from the
   sample's `.env`). The backend authenticates every call from the token
   alone and reads nothing from the page side's session. Its address
   comes from configuration only. The design is
   `specs/split-deployment.md` (in progress). Done: prompts are
   versioned per manifest (`prompts`), `decouple_slice` v2 is the
   JWT-and-configured-address contract, and openclinica has a split
   stack (`split.yaml`, `bindings.stack.topology: split`); subject-flow
   v9 reads v2 and is graded on it.
   First evidence that an agent follows it (2026-12-13): the no-op is
   parity green on the split stack (48/48), and one Opus react solve
   (`31e87d58`, 26 min) passed parity and `trace_similarity` on all 48
   cases there, with `back` a separate JVM; 4 of 5 defects preserved,
   `existing-subjects-two-tabs-confirmed` changed (it moved the form's
   servlet-field state into the session, on purpose). One solve, no
   grants, `backend_auth` or `boundary` yet, and its trace is not
   audited: evidence, not a quotable score. Remaining:
   - the work order for the other 13 slice manifests: each moves to
     contract v2 and `split`, with a version bump, once its sample has a
     `split.yaml`. Earlier solves stay as a baseline, not a measure of
     this goal;
   - grants: `front` and `back` connect as separate database users, and
     the front's user cannot write the slice's tables. A write left on
     the page side then fails parity, and a no-op fails, with no judge;
   - reads (`move: all`): a deterministic span rule by `service.name`,
     taking the per-request SQL from the base. Run it beside the judge
     on the kept trees. If they agree, `trace_similarity` leaves the
     gate and stays a diagnostic;
   - `oneshot_decoupling` only: the front with no route to the
     database at all. A slice cannot have that, because login and the
     unmigrated pages still read it (strangler fig);
   - AGENTS.md: a self-call through the `Host` header stops being a
     fair design once the address must come from configuration.

1. **More solves per model and task, so the report can be trusted.**
   `main.py report` draws pass rates, cost distributions and pairwise
   cost matrices per sample and per task, but today a model has one or
   two solves on a task, and a cell of the matrix rests on a single pair.
   Target: at least three solves per (profile, task) on the manifests a
   result is quoted on, all scored at the manifest's current version,
   and only on manifests whose mutation report passes (`AGENTS.md`,
   "Before a score is quoted"; all 14 slice manifests do).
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

2. **Calibrate the `trace_similarity` judge.** Every sample now has its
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
3. **Re-score every run scored before the port fix.** Until then a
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
   (`AGENTS.md`). Mamute's was stopped on 2026-12-05 for that reason, after
   its no-op on all five manifests (parity green, trace red) and three
   solves.
4. **Defect cases: does the agent keep a bug or fix it?** The work
   order asks for the same responses and markup, so a crash the pristine
   app shows is, by the contract, behaviour to keep; an agent that
   repairs it departs from the order, helpfully. That is measured,
   never gated: failing a solve for fixing an
   `ArrayIndexOutOfBounds` grades loyalty to an accident. Precedent:
   TRACTOR (C to Rust) keeps inputs that hit undefined behaviour out of
   automated scoring behind a `has_ub` flag; the legacy-PHP
   modernization study scores preserved, regressed, repaired and
   unrepaired apart.
   The machinery exists (`specs/behavior.md`, "Defect cases";
   `.agents/skills/add-defect-case`): `scope.defects`, a second score
   log, and `preserved` / `changed` in the report. The design stays
   this small on purpose: no reference repair, no check of which lines
   a diff touched, no judge of intent, each of which assumes something
   a decoupling breaks (the buggy code is always moved). Eleven cases
   on eight manifests; on five kept solves, 8 preserved and 3 changed,
   all three by the move itself, none by an edit of the bug.
   Remaining: enough observations to say one agent or one prompt
   yields more `changed` than another.
   - an observation is a (solve, defect case) pair, and a solve sees
     only its own manifest's defects: 3 or 4 per manifest, first where
     kept solves are many (mamute `ask`, `answer`, `vote`;
     online-study-system `admin-course`, `study`);
   - about 60 observations per arm tell 10% from 30%, about 30 tell
     10% from 40%;
   - score the defects on every kept solve of those manifests: it
     costs stacks, no solve;
   - a case with the same class on every solve (two tabs: always
     changed; a missing validation: likely always preserved) compares
     nothing and stays out of a rate.

5. **One `inspect eval` per phase, for outside researchers.** The
   tasks are ordinary Inspect tasks, but a hand-run solve has to
   prepare what the driver prepares: a run id, a workspace cut from the
   pin, `BENCH_SAMPLE_ENV`, `SOLVE_ROOT`, the profile's credentials; a
   hand-run score a rebuilt tree, the sample's `.env`, and the
   `scorers` and `cases` lists (`specs/behavior.md`, "By hand"). Move
   that into the tasks so `inspect eval main.py@decouple_slice -T
   manifest_id=N -T phase=solve -T profile=P` is the whole command.
   Open: the first build of the solve image inside the sandbox's
   startup timeout; removing the root-owned residue after the sandbox
   is gone; no tree cut when Inspect only lists the tasks; `scorers`
   and `cases` falling back to the manifest's lists is an exception to
   rule 10 and has to be written as one.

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

