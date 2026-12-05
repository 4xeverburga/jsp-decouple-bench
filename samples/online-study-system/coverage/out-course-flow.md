# Coverage — `out-course-flow` (online-study-system)

## 1. Handler coverage (claim vs. execution)

**2/2 slice handlers driven and verified.**

### `com.wxs.controller.StudentController`

| handler             | slice   | claimed by                                     | executed by                                    | status            |
|---------------------|---------|------------------------------------------------|------------------------------------------------|-------------------|
| `selectedCourse`    | yes     | out-course-flow__out-course-deletes-enrollment | out-course-flow__out-course-deletes-enrollment | verified          |
| `outCourse`         | yes     | out-course-flow__out-course-deletes-enrollment | out-course-flow__out-course-deletes-enrollment | verified          |
| `stuCourseShow`     |         | —                                              | out-course-flow__out-course-deletes-enrollment | outside the slice |
| `findCourse`        |         | —                                              | —                                              | outside the slice |
| `stuSelectedCourse` |         | —                                              | —                                              | outside the slice |
| `startStudy`        |         | —                                              | —                                              | outside the slice |
| `changePeriod`      |         | —                                              | —                                              | outside the slice |
| `backPeriod`        |         | —                                              | —                                              | outside the slice |
| `startExam`         |         | —                                              | —                                              | outside the slice |
| `saveExam`          |         | —                                              | —                                              | outside the slice |
| `overCourse`        |         | —                                              | —                                              | outside the slice |
| `logout`            |         | —                                              | —                                              | outside the slice |
| `showSelf`          |         | —                                              | —                                              | outside the slice |
| `recharge`          |         | —                                              | —                                              | outside the slice |
| `updateBalance`     |         | —                                              | —                                              | outside the slice |
| `passwordRest`      |         | —                                              | —                                              | outside the slice |

## 2. Line and branch coverage (JaCoCo, per case)

Slice = the lines of the slice's handlers; controller = the whole source file. Branches over several cases are a lower bound.

### `StudentController`

| case                                           | slice lines   | slice branches   | controller lines   | controller branches   |
|------------------------------------------------|---------------|------------------|--------------------|-----------------------|
| out-course-flow__out-course-deletes-enrollment | 85% (11/13)   | n/a              | 33% (48/145)       | 21% (5/24)            |
| **all cases**                                  | 85% (11/13)   | n/a              | 33% (48/145)       | 21% (5/24)            |

App lines executed per case: out-course-flow__out-course-deletes-enrollment 17% (349/2032)
