# Mutation — recharge-flow v4, PIT 1.30.2

**20/21 killed (95%)**; 0 non-viable, not counted.

Equivalent: 1

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class             |   line | method        | operator                          | mutant                                                  | status   | by   |
|-------------------|--------|---------------|-----------------------------------|---------------------------------------------------------|----------|------|
| StudentController |    467 | updateBalance | RemoveConditionalMutator_EQUAL_IF | removed conditional - replaced equality check with true | survived | —    |

## Survivors, read

- 467 `if (student != null)` in `updateBalance`: a defensive null check. The page recharges the signed-in student, who always exists, so the mutant is equivalent.
