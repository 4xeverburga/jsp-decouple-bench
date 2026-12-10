# Mutation — admin-teacher-flow v1, PIT 1.30.2

**45/46 killed (98%)**; 0 non-viable, not counted.

Equivalent: 1

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class           |   line | method      | operator              | mutant                                           | status   | by   |
|-----------------|--------|-------------|-----------------------|--------------------------------------------------|----------|------|
| AdminController |    317 | showTeacher | VoidMethodCallMutator | removed call to com/wxs/po/PagingVO::setToPageNo | survived | —    |

## Survivors, read

- 317 `setToPageNo(1)` in `showTeacher` when no page is asked: `PagingVO` already starts at page 1 with offset 0, so the mutant is equivalent.
