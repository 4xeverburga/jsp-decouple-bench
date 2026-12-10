# Mutation — admin-student-flow v6, PIT 1.30.2

**35/38 killed (92%)**; 0 non-viable, not counted.

Equivalent: 3

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class           |   line | method        | operator                            | mutant                                                   | status   | by   |
|-----------------|--------|---------------|-------------------------------------|----------------------------------------------------------|----------|------|
| AdminController |    212 | showStudent   | VoidMethodCallMutator               | removed call to com/wxs/po/PagingVO::setToPageNo         | survived | —    |
| AdminController |    234 | addStudent    | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false | survived | —    |
| AdminController |    281 | removeStudent | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false | survived | —    |

## Survivors, read

- 212 `setToPageNo(1)` in `showStudent` when no page is asked: `PagingVO` already starts at page 1 with offset 0, so the mutant is equivalent.
- 234 `if (userlogin != null)` in `addStudent`: `userlogin` is assigned `null` on the line before, so the branch is dead code and the mutant equivalent.
- 281 `while (flag == false)` in `removeStudent`: forcing the loop adds at most one pass that finds no enrollment and deletes nothing; `remove-student-cascades` covers the loop itself. Equivalent.
