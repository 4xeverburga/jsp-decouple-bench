# Mutation — teacher-mark-flow v5, PIT 1.30.2

**35/38 killed (92%)**; 0 non-viable, not counted.

Equivalent: 2

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class             |   line | method                 | operator                            | mutant                                                         | status   | by   |
|-------------------|--------|------------------------|-------------------------------------|----------------------------------------------------------------|----------|------|
| TeacherController |     99 | getStudentCourseCustom | NonVoidMethodCallMutator            | removed call to com/wxs/po/Teacher::getName                    | survived | —    |
| TeacherController |    105 | getStudentCourseCustom | VoidMethodCallMutator               | removed call to com/wxs/po/StudentCourseCustom::setTeacherName | survived | —    |
| TeacherController |    181 | gradeCourse            | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false       | survived | —    |

## Survivors, read

- 99 and 105 `getStudentCourseCustom`: the teacher's name is looked up and set, but no page of this slice renders it (`teacherName` appears only in the student course lists and the admin's course list). Equivalent for this slice.
- 181 `if (id == null)` in `gradeCourse`: every link to the page carries the course id, so the page never sends it without one. Not reachable from the app's own pages.
