# Mutation — subject-flow v7, PIT 1.30.2

**111/150 killed (74%)** (a fixed sample of 150 of 1072); 0 non-viable, not counted.

Equivalent: 19

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class                    |   line | method                   | operator                            | mutant                                                                                                                      | status      | by   |
|--------------------------|--------|--------------------------|-------------------------------------|-----------------------------------------------------------------------------------------------------------------------------|-------------|------|
| AddNewSubjectServlet     |    187 | processRequest           | ConditionalsBoundaryMutator         | changed conditional boundary                                                                                                | survived    | —    |
| AddNewSubjectServlet     |    259 | processRequest           | VoidMethodCallMutator               | removed call to java/util/Calendar::setTime                                                                                 | survived    | —    |
| AddNewSubjectServlet     |    317 | processRequest           | InlineConstantMutator               | Substituted 1 with 0                                                                                                        | survived    | —    |
| AddNewSubjectServlet     |    348 | processRequest           | InlineConstantMutator               | Substituted 1 with 0                                                                                                        | survived    | —    |
| AddNewSubjectServlet     |    410 | processRequest           | NonVoidMethodCallMutator            | removed call to java/util/ArrayList::isEmpty                                                                                | survived    | —    |
| AddNewSubjectServlet     |    462 | processRequest           | NonVoidMethodCallMutator            | removed call to java/util/ResourceBundle::getString                                                                         | no_coverage | —    |
| AddNewSubjectServlet     |    491 | processRequest           | NonVoidMethodCallMutator            | removed call to java/lang/String::equals                                                                                    | survived    | —    |
| AddNewSubjectServlet     |    552 | processRequest           | NonVoidMethodCallMutator            | removed call to org/akaza/openclinica/bean/submit/SubjectBean::getDateOfBirth                                               | survived    | —    |
| AddNewSubjectServlet     |    553 | processRequest           | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/form/FormProcessor::addPresetValue                                            | survived    | —    |
| AddNewSubjectServlet     |    556 | processRequest           | InlineConstantMutator               | Substituted 0 with 1                                                                                                        | no_coverage | —    |
| AddNewSubjectServlet     |    564 | processRequest           | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                                             | no_coverage | —    |
| AddNewSubjectServlet     |    564 | processRequest           | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/form/FormProcessor::addPresetValue                                            | no_coverage | —    |
| AddNewSubjectServlet     |    565 | processRequest           | NonVoidMethodCallMutator            | removed call to java/text/SimpleDateFormat::parse                                                                           | no_coverage | —    |
| AddNewSubjectServlet     |    565 | processRequest           | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                                             | no_coverage | —    |
| AddNewSubjectServlet     |    565 | processRequest           | InlineConstantMutator               | Substituted 0 with 1                                                                                                        | no_coverage | —    |
| AddNewSubjectServlet     |    565 | processRequest           | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/submit/SubjectBean::setDateOfBirth                                               | no_coverage | —    |
| AddNewSubjectServlet     |    565 | processRequest           | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::append                                                                             | no_coverage | —    |
| AddNewSubjectServlet     |    569 | processRequest           | NonVoidMethodCallMutator            | removed call to java/text/SimpleDateFormat::parse                                                                           | no_coverage | —    |
| AddNewSubjectServlet     |    576 | processRequest           | VoidMethodCallMutator               | removed call to org/akaza/openclinica/control/form/FormProcessor::addPresetValue                                            | no_coverage | —    |
| AddNewSubjectServlet     |    599 | processRequest           | NonVoidMethodCallMutator            | removed call to java/lang/String::equals                                                                                    | survived    | —    |
| AddNewSubjectServlet     |    692 | processRequest           | NonVoidMethodCallMutator            | removed call to java/util/ResourceBundle::getString                                                                         | no_coverage | —    |
| AddNewSubjectServlet     |    736 | processRequest           | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                                                    | survived    | —    |
| AddNewSubjectServlet     |    925 | mayProceed               | NonVoidMethodCallMutator            | removed call to java/lang/StringBuilder::toString                                                                           | survived    | —    |
| AddNewSubjectServlet     |    972 | saveFieldNotes           | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                                                    | survived    | —    |
| AddNewSubjectServlet     |    978 | saveFieldNotes           | RemoveConditionalMutator_ORDER_ELSE | removed conditional - replaced comparison check with false                                                                  | survived    | —    |
| AddNewSubjectServlet     |    986 | saveFieldNotes           | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/managestudy/DiscrepancyNoteBean::setEntityType                                   | survived    | —    |
| AddNewSubjectServlet     |   1007 | saveFieldNotes           | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/managestudy/DiscrepancyNoteBean::setResStatus                                    | no_coverage | —    |
| AddNewSubjectServlet     |   1024 | saveFieldNotes           | RemoveConditionalMutator_ORDER_IF   | removed conditional - replaced comparison check with true                                                                   | no_coverage | —    |
| AddNewSubjectServlet     |   1024 | saveFieldNotes           | RemoveConditionalMutator_ORDER_ELSE | removed conditional - replaced comparison check with false                                                                  | no_coverage | —    |
| AddNewSubjectServlet     |   1027 | saveFieldNotes           | NonVoidMethodCallMutator            | removed call to org/akaza/openclinica/bean/managestudy/DiscrepancyNoteBean::getResolutionStatusId                           | no_coverage | —    |
| AddNewSubjectServlet     |   1042 | displaySubjects          | RemoveConditionalMutator_ORDER_ELSE | removed conditional - replaced comparison check with false                                                                  | no_coverage | —    |
| AddNewSubjectServlet     |   1042 | displaySubjects          | RemoveConditionalMutator_ORDER_IF   | removed conditional - replaced comparison check with true                                                                   | no_coverage | —    |
| AddNewSubjectServlet     |   1043 | displaySubjects          | NonVoidMethodCallMutator            | removed call to java/util/ArrayList::get                                                                                    | no_coverage | —    |
| AddNewSubjectServlet     |   1046 | displaySubjects          | InlineConstantMutator               | Substituted 0 with 1                                                                                                        | no_coverage | —    |
| AddNewSubjectServlet     |   1048 | displaySubjects          | NonVoidMethodCallMutator            | removed call to org/akaza/openclinica/bean/managestudy/StudySubjectBean::getStudyId                                         | no_coverage | —    |
| AddNewSubjectServlet     |   1058 | displaySubjects          | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/submit/DisplaySubjectBean::setSubject                                            | no_coverage | —    |
| AddNewSubjectServlet     |   1059 | displaySubjects          | VoidMethodCallMutator               | removed call to org/akaza/openclinica/bean/submit/DisplaySubjectBean::setStudySubjectIds                                    | no_coverage | —    |
| ListStudySubjectsServlet |     70 | mayProceed               | RemoveConditionalMutator_EQUAL_IF   | removed conditional - replaced equality check with true                                                                     | no_coverage | —    |
| ListStudySubjectsServlet |    210 | getEventDefinitionCRFDAO | NullReturnValsMutator               | replaced return value with null for org/akaza/openclinica/control/submit/ListStudySubjectsServlet::getEventDefinitionCRFDAO | survived    | —    |

## Survivors, read

Of the 39 not killed, 19 are equivalent; on the other 131, 111 are
killed (85%). Lines are `AddNewSubjectServlet`'s unless named.

Equivalent:

- 1042–1059 `displaySubjects` (7 mutants): nothing calls it.
- 187 `getParentStudyId() > 0` made `>= 0`: in a parent study the id
  looked up is the study's own, so the same setting is read again.
- 259 `Calendar.setTime(today)` removed: `getInstance()` is already now.
- 317, 348 the in-tree flag made false: the refusal is already in
  `errors`, and the error branch never reads `showExistingRecord`.
- 410 `classes.isEmpty()` removed: the loop it guards runs over the
  same empty list.
- 491, 553 each preset of the typed date of birth: the other one sets
  the same value in the same request.
- 462 `getString` of the location error: its guard,
  `location == null && location.length() == 0`, can never hold.
- 736 `showExistingRecord` forced false: the label it presets is preset
  again by Save and Add Next (830) and unused after Done.
- 972 `sb == null` forced false: `sb` is `currentStudy`, never null.
- 978 the re-fetch of a field's notes when an event CRF is given: this
  servlet passes -1, and the re-fetch returns the same list.
- 986 `setEntityType` removed: the note popup was opened with the same
  entity type (`name=subject`, `name=studySub`) it would set.

Only the year-only crash tells apart:

- 552, 556, 564, 565, 569, 576 (11 mutants): an existing subject with
  a date of birth on record but not collected, entered in a study that
  collects the full date. The pristine app throws at 562 (it splits the
  typed `dd-MMM-yyyy` on `/`); that case is
  `subject-flow__existing-subject-year-only`, kept out of `scope.cases`
  as a defect (ROADMAP, defect cases).

Unreachable from the app's own pages or data:

- 692 `could_not_create_subject`: only when the insert fails.
- 599 `y.equals("0001")` removed: no page writes year 0001; a
  not-collected date of birth is stored as null.
- 1007, 1024, 1027 (4 mutants): the add form's note popup always sends
  a resolution status and starts a new thread, never a child note.

Reachable, and still missing a case:

- 925 the no-permission message, and `ListStudySubjectsServlet` 70
  `mayViewData`: both need a login without the admin's rights, which
  means a second account and its credentials in `env/.env`.
- `ListStudySubjectsServlet` 210 `getEventDefinitionCRFDAO` made null:
  read only to decide whether a subject can be signed, for an event past
  scheduled with an incomplete required CRF; that needs a CRF, its
  version, its event definition CRF and an event CRF seeded.
