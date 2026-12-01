# Mutation — select-course-flow v6

**13/15 non-stillborn mutants killed (87%)**; 0 did not compile.

A survivor is either a case still missing or an equivalent mutant: read each one before writing a case for it.

|   line | method            | operator     | mutant                                                                        | status      | by                                                        |
|--------|-------------------|--------------|-------------------------------------------------------------------------------|-------------|-----------------------------------------------------------|
|    176 | stuSelectedCourse | negate       | if (!(s == null)) {                                                           | killed      | select-course-flow__already-selected-refused              |
|    185 | stuSelectedCourse | negate       | if(!(price > balance)){                                                       | killed      | select-course-flow__insufficient-balance-blocks-selection |
|    185 | stuSelectedCourse | boundary     | if(price >= balance){                                                         | survived    | —                                                         |
|    186 | stuSelectedCourse | remove_throw | ;                                                                             | killed      | select-course-flow__insufficient-balance-blocks-selection |
|    189 | stuSelectedCourse | math         | balance += price;                                                             | killed      | select-course-flow__select-course-deducts-balance         |
|    191 | stuSelectedCourse | negate       | if(!(balance != student.getBalance())){                                       | killed      | select-course-flow__select-course-deducts-balance         |
|    192 | stuSelectedCourse | remove_call  | ;                                                                             | killed      | select-course-flow__select-course-deducts-balance         |
|    193 | stuSelectedCourse | remove_call  | ;                                                                             | killed      | select-course-flow__select-course-deducts-balance         |
|    198 | stuSelectedCourse | remove_call  | ;                                                                             | killed      | select-course-flow__select-course-deducts-balance         |
|    199 | stuSelectedCourse | remove_call  | ;                                                                             | killed      | select-course-flow__select-course-deducts-balance         |
|    200 | stuSelectedCourse | remove_call  | ;                                                                             | killed      | select-course-flow__select-course-deducts-balance         |
|    203 | stuSelectedCourse | remove_throw | ;                                                                             | killed      | select-course-flow__already-selected-refused              |
|    223 | selectedCourse    | literal      | List<StudentCourse> list = studentCourseService.findByStudentID(stuId, true); | killed      | select-course-flow__select-course-deducts-balance         |
|    227 | selectedCourse    | remove_call  | ;                                                                             | killed      | select-course-flow__select-course-deducts-balance         |
|    232 | selectedCourse    | remove_throw | ;                                                                             | no_coverage | —                                                         |
