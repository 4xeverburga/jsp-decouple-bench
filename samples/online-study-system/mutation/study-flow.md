# Mutation — study-flow v5, PIT 1.30.2

**45/47 killed (96%)**; 0 non-viable, not counted.

Equivalent: 2

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class             |   line | method                 | operator                 | mutant                                                         | status   | by   |
|-------------------|--------|------------------------|--------------------------|----------------------------------------------------------------|----------|------|
| StudentController |     98 | getStudentCourseCustom | NonVoidMethodCallMutator | removed call to com/wxs/po/Teacher::getName                    | survived | —    |
| StudentController |    103 | getStudentCourseCustom | VoidMethodCallMutator    | removed call to com/wxs/po/StudentCourseCustom::setTeacherName | survived | —    |

## Survivors, read

- 98 and 103 `getStudentCourseCustom`: the teacher's name is looked up and set, but no page of this slice renders it (`teacherName` appears only in the student course lists and the admin's course list). Equivalent for this slice.
