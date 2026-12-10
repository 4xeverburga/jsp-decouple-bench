# Mutation — select-course-flow v6, PIT 1.30.2

**44/46 killed (96%)**; 0 non-viable, not counted.

Equivalent: 1

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class             |   line | method            | operator                          | mutant                                                  | status   | by   |
|-------------------|--------|-------------------|-----------------------------------|---------------------------------------------------------|----------|------|
| StudentController |    185 | stuSelectedCourse | ConditionalsBoundaryMutator       | changed conditional boundary                            | survived | —    |
| StudentController |    191 | stuSelectedCourse | RemoveConditionalMutator_EQUAL_IF | removed conditional - replaced equality check with true | survived | —    |

## Survivors, read

- 185 `price > balance` made `>=`: only a balance exactly equal to the price tells them apart. **Open: a case still missing** (select a course whose price equals the balance; the original allows it).
- 191 `if (balance != student.getBalance())` forced true: they differ only for a free course, where the update writes the balance it already had. Equivalent.
