# ROADMAP

What is done, what is next, and what is parked. Decisions of record live in
`specs/`; this file is only direction.

## Next

1. **Raise the power of the slice cases.** The coverage bar is met on
   every `decouple_slice` manifest: each slice handler is driven, and
   each slice branch is driven or omitted with its reason (reports in
   `samples/<sample>/coverage/`). What is left is the cases' power,
   measured by mutation, and the instrument's blind spots.

   These targets grade the cases, never an agent: they read the pin's
   code, out of band, while a solve is judged only on its side effects.
   A manifest is done when:
   - **handlers**: every slice handler is driven by a case, or excused in
     `not_driven` — 100%;
   - **slice branches**: every branch is driven by a case, or *omitted*
     with its reason — 100% accounted for. A branch is omitted only when
     the app cannot reach it from a state it produces itself: through its
     own UI, from the dump plus legitimate seed rows. A defensive null
     check on an orphaned row, a `catch` for an infrastructure failure, or
     a server refusal the page's own script already prevents. Hard to
     reach is not a reason; a case is;
   - **mutation**: at least 80% of the non-equivalent mutants of the
     slice killed by parity, raised as the survivors are read. This is
     the number that is the cases' power; coverage only says where cases
     are missing.

   Lines get no target: they follow from branches.

   Rules for the work: an existing case and its golden are never edited;
   one may be deleted (git keeps it) once newer cases check everything it
   checks, final rows included. Every addition is a new case with its own
   `capture`, and the manifest's `version` is bumped so its earlier
   scores are not compared with the later ones. A branch that needs rows
   the dump lacks gets a case with its own `seed.sql`, which writes only
   what the app's own pages, or a user reaching that state without help,
   would write. Re-run `coverage` after each capture and keep the report
   beside the commit.

   Next:
   - **mutation (metric 3)** on every slice manifest. `main.py
     mutation` exists and was tried on `select-course-flow` v6: 13/15
     killed (`samples/online-study-system/mutation/`). Its survivor
     `price >= balance` needs a case with a balance equal to the price.
     Before the other manifests: leave `logger.*` calls and omitted lines
     out of the mutants, record equivalent survivors with their reason,
     and replay the unmutated tree first so a flaky case cannot count as
     a kill. 486 mutants across the 13 manifests, 303 of them in
     `subject-flow`, whose full build is minutes: there, compile only the
     mutated class into a layer over the pristine image, or grade a
     stratified sample and quote its interval;
   - **omitted branches in `scope.covers`**, keyed by the pin's source
     line, so the report reads covered / omitted / GAP per slice branch
     rather than a percentage, and mutation can skip those lines;
   - **the exact branch union in `coverage`**. The report's per-line
     maximum is a lower bound (two cases taking opposite sides each read
     1/2; `subject-flow` read 103/184 where the merged probes give
     169/184). `jacococli merge` the cases' `.exec` and report it against
     the class files of the image that ran them: another build's classes
     have another id and read 0%;
   - **below the controller** (service, DAO): `vote-flow`'s rule lives
     in `VotingMachine` and `watch-flow`'s toggle in
     `WatcherDAO.addOrRemove`, so both controllers read as covered and
     give 6 and 2 mutants;
   - **`covers` for the `whole-app` manifests**, which need several
     controllers each and a slice per route;
   - **more `AdminController` manifests** (course edit/remove/search,
     student edit/search), new so the scored ones stay comparable.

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
4. **Kimi K3.1 Pro against DeepSeek V4.1 Flash, react agent.** Same
   agent, provider and window; Kimi at `medium`, DeepSeek at `high`.
   Scored so far (DeepSeek judge): `admin-course-flow` Kimi 3/3;
   `study-flow` both parity 4/4, Kimi trace 3/4 (the false negative
   above); `teacher-mark-flow` both 2/2; `admin-student-flow` v6 Kimi
   parity 3/4, DeepSeek 4/4. Kimi's tree round-trips the legacy
   `PagingVO` through JSON, and its `setTotalCount` turns the page count
   back into a row count, so 12 students show one page. DeepSeek took
   about twice the time and tokens. Open: fresh DeepSeek solves of the
   slices it failed before (`exam`, `ask`, `answer`, `vote`, `watch`) and
   Kimi on the same, re-judged with the Haiku judge, two or three runs a
   slice before a model is called stronger.
5. **Prove the other CLI agents.** `opencode` 1.19.5 (DeepSeek V4.1 Flash,
   GLM 5.3 Flash), `claude` 2.1.311 (Opus 5.5, Sonnet 5.5) and native `react`
   have finished solves here; `codex` and `gemini` are registered in
   `src/harness/agents/registry.py` and have never run.

## Parked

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

