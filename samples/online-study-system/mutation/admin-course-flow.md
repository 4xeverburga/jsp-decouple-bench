# Mutation — admin-course-flow v6, PIT 1.30.2

**28/31 killed (90%)**; 0 non-viable, not counted.

Equivalent: 1

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class           |   line | method              | operator                          | mutant                                                  | status      | by   |
|-----------------|--------|---------------------|-----------------------------------|---------------------------------------------------------|-------------|------|
| AdminController |     59 | getCourseCustomList | RemoveConditionalMutator_EQUAL_IF | removed conditional - replaced equality check with true | survived    | —    |
| AdminController |     64 | getCourseCustomList | VoidMethodCallMutator             | removed call to com/wxs/po/CourseCustom::setTeacherName | no_coverage | —    |
| AdminController |    108 | showCourse          | VoidMethodCallMutator             | removed call to com/wxs/po/PagingVO::setToPageNo        | survived    | —    |

## Survivors, read

- 108 `setToPageNo(1)` in `showCourse` when no page is asked: `PagingVO` already starts at page 1 with offset 0, so the mutant is equivalent.
- 59 `if (teacherId != null)` in `getCourseCustomList`, and 64, its `else`: a course always has a teacher. `course.teacher_id` is `NOT NULL` with a foreign key, the add and edit forms submit a `<select>` of teachers, and `removeTeacher` refuses a teacher with courses. The app cannot produce the state, so no case is written; 64 stays counted as `no_coverage`.
