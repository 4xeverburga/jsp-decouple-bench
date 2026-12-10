# Mutation — watch-flow v5, PIT 1.30.2

**37/40 killed (92%)**; 0 non-viable, not counted.

Equivalent: 3

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class      |   line | method           | operator                          | mutant                                                     | status   | by   |
|------------|--------|------------------|-----------------------------------|------------------------------------------------------------|----------|------|
| WatcherDAO |     49 | add              | RemoveConditionalMutator_EQUAL_IF | removed conditional - replaced equality check with true    | survived | —    |
| WatcherDAO |     49 | add              | NonVoidMethodCallMutator          | removed call to org/mamute/dao/WatcherDAO::alreadyWatching | survived | —    |
| WatcherDAO |     84 | removeIfWatching | RemoveConditionalMutator_EQUAL_IF | removed conditional - replaced equality check with true    | survived | —    |

## Survivors, read

- 49 `if (!alreadyWatching(...))` in `add`, forced true, and the call to
  `alreadyWatching` removed (its `false` gives the same): on this route
  `add` is called only from `addOrRemove`, after the same check found the
  user not watching. The second check is redundant here, so both mutants
  are equivalent for this slice.
- 84 `if (managed != null)` in `removeIfWatching`, forced true:
  `addOrRemove` calls it only once `alreadyWatching` found that very
  watcher, so `managed` is never null here. Equivalent.
