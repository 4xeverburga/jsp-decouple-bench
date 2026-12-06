---
name: add-defect-case
description: >
  Add a defect case to a sample: a case that pins a bug of the pristine
  app (a crash, a lax validation, a wrong message, an inconsistent write)
  so a score can tell whether the agent kept it or fixed it. Covers
  finding a defect worth pinning, the outcome-neutral flow, the `defect`
  block, the reference repair, capture, and wiring it into
  `scope.defects` outside the gate. Use when asked to "add a bug case",
  "measure whether agents fix bugs", "pin this crash", or when a
  mutation report has survivors only a crash tells apart.
---

# Add a defect case — a bug the work order says to keep

The work order asks for the same responses and markup. A bug the pristine
app shows is therefore behaviour to keep, and an agent that repairs it
departs from the order, helpfully. A defect case measures which one the
agent did. It is **never gated**: failing a solve for fixing an
`ArrayIndexOutOfBounds` grades loyalty to an accident. How a score grades
one is `specs/behavior.md`; this skill is how to author one.

A defect case is an ordinary case (`add-bench-case`, `bench-case-principles`
hold for it in full) with four differences:

| | gate case | defect case |
|---|---|---|
| golden | `expect.json`, captured | `expect.json`, captured, **plus** `repaired.json` |
| `case.json` | contract | contract **plus** `"defect": {kind, where, why}` |
| flow | asserts the behaviour | asserts **nothing that differs between kept and fixed** |
| manifest | `scope.cases` | `scope.defects`, never `scope.cases` |

Its verdict is a class, not a pass: `preserved` (parity against
`expect.json`), `repaired` (parity against `repaired.json`), `changed`
(neither — the agent broke it some other way).

## 1. Find a defect worth pinning

Where they show up, cheapest first:

- **A mutation report's `no_coverage` block behind a throw.** Lines no
  case reaches because the pristine app crashes before them. openclinica
  `subject-flow` L552–576 sit behind the L562 crash; that is how
  `subject-flow__existing-subject-year-only` was found.
- **A 500 or a stack trace during capture or coverage.** Read the app
  log of the case's stack; `add-bench-case` omits these branches from a
  gate ("a case that records a 500 grades bug-for-bug fidelity") — this
  is where they go instead.
- **Reading the slice's handlers** for the usual legacy shapes: a parse
  that assumes one locale's format (`split("/")` on a `dd-MMM-yyyy`
  date), a guard that can never hold (`x == null && x.length() == 0`), a
  boundary off by one, a check on one field copied to the next without
  its name changed, an exception swallowed after half a write.

A candidate qualifies only if **all** of these hold. Each rule exists
because a defect that breaks it measures nothing:

1. **Inside the slice the manifest asks to move.** An agent never
   touches a bug outside it, so every solve "preserves" it.
2. **Reachable from a state the app writes itself** — its own pages,
   plus seed rows those pages would write (`add-bench-case` §1). A bug
   on impossible data is not a bug anyone would fix.
3. **Observable** in the artifacts or the declared tables: a crash page,
   a missing message, a row written or not.
4. **One obvious repair.** If two reasonable people would fix it two
   ways, `repaired.json` cannot be written and a fix grades as
   `changed`. Then keep it out, or narrow the case until the repair is
   forced.
5. **No gate case walks through it.** A gate case that crosses the
   defect makes every fix fail the gate, which is the gating this design
   forbids. Check every case in `scope.cases` that reaches the line
   (the coverage XMLs say which); split or re-seed the gate case if one
   does.
6. **Deterministic** like any case: the crash page carries no stack
   trace with a timestamp, thread name or memory address — or the
   normalizer drops it.

## 2. Classify it

`kind` is one of a short list, so the report can count them:

- `crash` — an exception the user sees (500, error page, blank page);
- `lax-validation` — input the app should refuse and stores;
- `wrong-message` — the right refusal or result, said wrongly (a
  message naming the wrong field, a success message on a failure);
- `inconsistent-write` — rows written and an error shown, or the
  reverse;
- `dead-guard` — a check that never fires (its branch is unreachable
  code in the pristine app).

One kind per case. A study needs several defects per sample, of
different kinds, before any share is quoted (ROADMAP, defect cases).

## 3. Author `case.json`

Copy a sibling case and add the block, hand-written like `auth_notes`:

```json
"defect": {
  "kind": "crash",
  "where": "org.akaza.openclinica.control.submit.AddNewSubjectServlet:562",
  "why": "Splits the typed date of birth on '/', but en-US dates are dd-MMM-yyyy: ArrayIndexOutOfBoundsException for a person whose stored date of birth is the year only."
}
```

`where` is a class and line at the pin, so a reviewer can open it. `why`
says what the code does and what the user sees, never what the fix is —
that is `repair.patch`.

## 4. Author an outcome-neutral `flow.py`

The same flow runs on a tree that kept the bug and on one that fixed
it, and must produce artifacts on both. So:

- **No `assert` on the defective outcome**, and none on the repaired
  one. A crash assertion turns every fix into `FlowAssertionError`, a
  failure instead of a `repaired` verdict.
- **No wait that only one outcome satisfies.** Wait on navigation
  (`expect_navigation`, `domcontentloaded`), never on a selector only
  the error page or only the success page has.
- **Snapshot after the act, and the list after that**, as
  `subject-flow__existing-subject-year-only` does (`dom_result`,
  `alerts_result`, `dom_list`): the rows and the list are where a fix
  that half-works shows as `changed`.
- Assertions on the **arrange** are fine and wanted (the seed loaded,
  the form shows): they hold on both trees.

## 5. Write the reference repair, `repair.patch`

The smallest change to the pin that a careful engineer would make,
beside the case as a unified diff against the pinned commit. It is the
source `repaired.json` comes from (§6), and it is what a reviewer reads
to agree the repair is the obvious one (rule 4). Keep it to the defect:
a patch that also tidies the method changes what `repaired` means.

Prove it on a scratch copy of the pin, never in `BENCH_CHECKOUT`: apply
it, build, play the flow by hand or through a fixture record, and see
the outcome you expect.

## 6. Capture both goldens

`expect.json` is captured from the pristine pin, twice, exactly as
`add-bench-case` §5–6; only `captured_at` may move.

`repaired.json` has the same shape and comes from the pin **with
`repair.patch` applied** — captured, not typed, for the same reason
`expect.json` is never hand-edited.

```bash
uv run python main.py capture --manifest N --case <id>   # expect.json
uv run python main.py capture --manifest N --repaired --case <id>
```

The first needs the id named: with no `--case`, `capture` freezes the
gate cases only. The second cuts the pin, applies the case's
`repair.patch` and freezes `repaired.json` from that tree; it writes no
`trace.json`, and refuses a play that equals `expect.json` (§7). Capture
it twice too. `score` refuses a defect case that has no `repaired.json`.

## 7. Prove the case sees the defect

On the pristine pin the case equals `expect.json`: score the sample's
no-op record with `--case <id>` and `report` must class it `preserved`.
On the pin plus `repair.patch` it must **differ** from `expect.json`;
`capture --repaired` refuses otherwise. If it does, the artifacts do not
observe the bug — back to §4.

## 8. Wire it in

In `seeds/manifests.json`, beside `scope.cases`:

```json
"defects": ["subject-flow__existing-subject-year-only"]
```

Rules 2 and 3 of `AGENTS.md` hold unchanged: the agent sees neither
list, and `seeds/prompts/` never names a defect or hints at one. A work
order that says "keep the bugs" or "fix the bugs" measures the prompt,
not the agent; leave the order exactly as the gate cases have it.

Defects do not change the manifest's mutation measurement (it reads
`scope.cases` only), but the mutation report must say which survivors
only a defect tells apart, under its own heading, naming the case.

## Checklist

- [ ] Qualifies on all six rules of §1, each checked, not assumed.
- [ ] `defect` block present; `kind` from §2; `where` opens at the pin.
- [ ] Flow asserts nothing outcome-dependent; artifacts after the act
      and the list.
- [ ] `expect.json` captured twice, identical but for `captured_at`.
- [ ] `repair.patch` is minimal and applies to the pin.
- [ ] `repaired.json` captured twice, identical but for `captured_at`.
- [ ] The no-op record scores `preserved`.
- [ ] In `scope.defects`, not in `scope.cases`; no gate case crosses it.
- [ ] Nothing in the sample tree or the prompts names it.
