# Mutation — subject-flow v9, PIT 1.30.2

Measured on v8. v9 changed the work order (`decouple_slice` v2) and the stack (`split`), not the cases or their goldens, so this measurement carries over.

**111/150 killed (74%)** (a fixed sample of 150 of 1072); 0 non-viable, not counted.

Equivalent: 13

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class                    |   line | method           | operator                            | mutant                                                                                               | status      | by   |
|--------------------------|--------|------------------|-------------------------------------|------------------------------------------------------------------------------------------------------|-------------|------|
| AddNewSubjectServlet     |    171 | processRequest   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/service/StudyParameterConfig::setSubjectPersonIdRequired  | survived    | —    |
| AddNewSubjectServlet     |    215 | processRequest   | RemoveConditionalMutator_EQUAL_IF   | removed conditional - replaced equality check with true                                              | survived    | —    |
| AddNewSubjectServlet     |    248 | processRequest   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/form/DiscrepancyValidator::alwaysExecuteLastValidation | no_coverage | —    |
| AddNewSubjectServlet     |    390 | processRequest   | RemoveConditionalMutator_ORDER_IF   | removed conditional - replaced comparison check with true                                            | survived    | —    |
| AddNewSubjectServlet     |    461 | processRequest   | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                             | survived    | —    |
| AddNewSubjectServlet     |    462 | processRequest   | NonVoidMethodCallMutator            | removed call to java/util/ResourceBundle::getString                                                  | no_coverage | —    |
| AddNewSubjectServlet     |    491 | processRequest   | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                             | survived    | —    |
| AddNewSubjectServlet     |    559 | processRequest   | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                             | no_coverage | —    |
| AddNewSubjectServlet     |    564 | processRequest   | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                      | no_coverage | —    |
| AddNewSubjectServlet     |    564 | processRequest   | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                      | no_coverage | —    |
| AddNewSubjectServlet     |    564 | processRequest   | InlineConstantMutator               | Substituted 0 with 1                                                                                 | no_coverage | —    |
| AddNewSubjectServlet     |    564 | processRequest   | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                      | no_coverage | —    |
| AddNewSubjectServlet     |    565 | processRequest   | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                      | no_coverage | —    |
| AddNewSubjectServlet     |    565 | processRequest   | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                      | no_coverage | —    |
| AddNewSubjectServlet     |    568 | processRequest   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/form/FormProcessor::addPresetValue                     | no_coverage | —    |
| AddNewSubjectServlet     |    576 | processRequest   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/form/FormProcessor::addPresetValue                     | no_coverage | —    |
| AddNewSubjectServlet     |    577 | processRequest   | NonVoidMethodCallMutator            | removed call to java/text/SimpleDateFormat::parse                                                    | no_coverage | —    |
| AddNewSubjectServlet     |    617 | processRequest   | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                      | no_coverage | —    |
| AddNewSubjectServlet     |    617 | processRequest   | NonVoidMethodCallMutator            | removed call to java/text/SimpleDateFormat::parse                                                    | no_coverage | —    |
| AddNewSubjectServlet     |    618 | processRequest   | IncrementsMutator                   | Changed increment from 1 to -1                                                                       | no_coverage | —    |
| AddNewSubjectServlet     |    647 | processRequest   | InlineConstantMutator               | Substituted 32 with 33                                                                               | survived    | —    |
| AddNewSubjectServlet     |    657 | processRequest   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/submit/SubjectBean::setDateOfBirth                        | survived    | —    |
| AddNewSubjectServlet     |    775 | processRequest   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/submit/AddNewSubjectServlet::saveFieldNotes            | survived    | —    |
| AddNewSubjectServlet     |    931 | mayProceed       | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/submit/AddNewSubjectServlet::addPageMessage            | no_coverage | —    |
| AddNewSubjectServlet     |    972 | saveFieldNotes   | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                             | survived    | —    |
| AddNewSubjectServlet     |   1003 | saveFieldNotes   | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                             | survived    | —    |
| AddNewSubjectServlet     |   1004 | saveFieldNotes   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/managestudy/DiscrepancyNoteBean::setResStatus             | no_coverage | —    |
| AddNewSubjectServlet     |   1008 | saveFieldNotes   | NonVoidMethodCallMutator            | removed call to org/akaza/openclinica/bean/core/ResolutionStatus::getId                              | no_coverage | —    |
| AddNewSubjectServlet     |   1008 | saveFieldNotes   | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/managestudy/DiscrepancyNoteBean::setResolutionStatusId    | no_coverage | —    |
| AddNewSubjectServlet     |   1024 | saveFieldNotes   | ConditionalsBoundaryMutator         | changed conditional boundary                                                                         | no_coverage | —    |
| AddNewSubjectServlet     |   1046 | displaySubjects  | ConditionalsBoundaryMutator         | changed conditional boundary                                                                         | no_coverage | —    |
| ListStudySubjectsServlet |     74 | mayProceed       | NonVoidMethodCallMutator            | removed call to java/util/ResourceBundle::getString                                                  | no_coverage | —    |
| ListStudySubjectsServlet |     74 | mayProceed       | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/submit/ListStudySubjectsServlet::addPageMessage        | no_coverage | —    |
| ListStudySubjectsServlet |     74 | mayProceed       | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                      | no_coverage | —    |
| ListStudySubjectsServlet |     93 | processRequest   | VoidMethodCallMutator               | removed call to javax/servlet/http/HttpServletRequest::setAttribute                                  | survived    | —    |
| ListStudySubjectsServlet |    100 | processRequest   | NonVoidMethodCallMutator            | removed call to javax/servlet/http/HttpServletRequest::getAttribute                                  | survived    | —    |
| ListStudySubjectsServlet |    109 | processRequest   | RemoveConditionalMutator_ORDER_IF   | removed conditional - replaced comparison check with true                                            | survived    | —    |
| ListStudySubjectsServlet |    199 | getStudyDAO      | RemoveConditionalMutator_EQUAL_IF   | removed conditional - replaced equality check with true                                              | survived    | —    |
| ListStudySubjectsServlet |    214 | getStudyGroupDAO | RemoveConditionalMutator_EQUAL_IF   | removed conditional - replaced equality check with true                                              | survived    | —    |

## Survivors, read

Of the 39 not killed, 13 are equivalent; of the other 137, 111 are
killed (81%). Lines are `AddNewSubjectServlet`'s unless named. The
sample is v8's own: the version is part of each mutant's key, so none of
v7's reading carries over by line.

Equivalent:

- 215 `!existingSubShown` forced true: the confirmation request then
  re-reads `DOB`, `YOB`, `GENDER`, which only the first submission's
  branch (478–635) reads, and which every first submission sets again.
- 390 the parent lookup made unconditional: in a parent study it asks
  for study 0, and a parent's `parent_study_id` is stored null.
- 461 `location == null && location.length() == 0` forced false, and
  462 the message it guards: the guard can never hold.
- 491 the preset of the typed date of birth for an existing subject
  whose own was not collected: 553 presets the same value.
- 647 a blank gender as `' '` made `'!'`: `SubjectDAO` stores anything
  but `m` or `f` as null.
- 657 `setDateOfBirth(null)` removed: the subject is a new bean.
- 972 `sb == null` forced false: `sb` is `currentStudy`, never null.
- 1046 `displaySubjects`: nothing calls it.
- `ListStudySubjectsServlet` 93, the `label` request attribute: the
  add overlay (`addNewSubjectExpressNew.jsp`) sets a page-scoped
  `label` from the presets, which hides it.
- `ListStudySubjectsServlet` 109, the navbar search forced on: with no
  label typed it looks up `""`, which no subject can have, and lists.
- `ListStudySubjectsServlet` 199, 214: a DAO built afresh on every
  call instead of once; they hold no state.

Only the year-only crash tells apart:

- 559, 564 (4), 565 (2), 568, 576, 577: an existing subject with a date
  of birth on record but not collected, entered in a study that collects
  the full date. The pristine app throws at 562; that case is
  `subject-flow__existing-subject-year-only`, a defect.

Unreachable from the app's own pages or data:

- 248 `alwaysExecuteLastValidation`: its guard reads a parameter named
  `INPUT_DOB`, which no form sends.
- 617 (2), 618: the year-of-birth branch for a stored year `0001`; no
  page writes it, and a not-collected date is null (read as `"null"`).
- 1003, 1004, 1008 (2), 1024: the add form's note popup always sends a
  resolution status and starts a new thread.

Reachable, and still missing a case:

- 171 the parent's Person ID setting copied onto the session's study:
  needs a site whose own setting differs from its parent's, or the
  setting changed by someone else while this user is logged in.
- 775 the note on the enrollment date: no case attaches one.
- 931, and `ListStudySubjectsServlet` 74 (3): the no-permission path,
  which needs a second account and its credentials in `env/.env`.
- `ListStudySubjectsServlet` 100, the presets an overlay refusal hands
  back to the list: no case looks at the overlay's fields after one.

