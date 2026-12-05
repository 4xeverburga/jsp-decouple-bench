# Coverage — `recharge-flow` (online-study-system)

## 1. Handler coverage (claim vs. execution)

**2/2 slice handlers driven and verified.**

### `com.wxs.controller.StudentController`

| handler             | slice   | claimed by                                 | executed by                                | status            |
|---------------------|---------|--------------------------------------------|--------------------------------------------|-------------------|
| `recharge`          | yes     | recharge-flow__recharge-increments-balance | recharge-flow__recharge-increments-balance | verified          |
| `updateBalance`     | yes     | recharge-flow__recharge-increments-balance | recharge-flow__recharge-increments-balance | verified          |
| `stuCourseShow`     |         | —                                          | recharge-flow__recharge-increments-balance | outside the slice |
| `findCourse`        |         | —                                          | —                                          | outside the slice |
| `stuSelectedCourse` |         | —                                          | —                                          | outside the slice |
| `selectedCourse`    |         | —                                          | —                                          | outside the slice |
| `startStudy`        |         | —                                          | —                                          | outside the slice |
| `changePeriod`      |         | —                                          | —                                          | outside the slice |
| `backPeriod`        |         | —                                          | —                                          | outside the slice |
| `startExam`         |         | —                                          | —                                          | outside the slice |
| `saveExam`          |         | —                                          | —                                          | outside the slice |
| `outCourse`         |         | —                                          | —                                          | outside the slice |
| `overCourse`        |         | —                                          | —                                          | outside the slice |
| `logout`            |         | —                                          | —                                          | outside the slice |
| `showSelf`          |         | —                                          | —                                          | outside the slice |
| `passwordRest`      |         | —                                          | —                                          | outside the slice |

## 2. Line and branch coverage (JaCoCo, per case)

Slice = the lines of the slice's handlers; controller = the whole source file. Branches over several cases are a lower bound.

### `StudentController`

| case                                       | slice lines   | slice branches   | controller lines   | controller branches   |
|--------------------------------------------|---------------|------------------|--------------------|-----------------------|
| recharge-flow__recharge-increments-balance | 100% (9/9)    | 50% (1/2)        | 23% (34/145)       | 17% (4/24)            |
| **all cases**                              | 100% (9/9)    | 50% (1/2)        | 23% (34/145)       | 17% (4/24)            |

App lines executed per case: recharge-flow__recharge-increments-balance 14% (280/2032)
