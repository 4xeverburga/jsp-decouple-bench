# Mutation — ask-flow v7, PIT 1.30.2

**69/82 killed (84%)**; 0 non-viable, not counted.

Equivalent: 8

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class              |   line | method       | operator                      | mutant                                                                                     | status   | by   |
|--------------------|--------|--------------|-------------------------------|--------------------------------------------------------------------------------------------|----------|------|
| QuestionController |    152 | showQuestion | VoidMethodCallMutator         | removed call to org/mamute/controllers/QuestionController::showQuestion                    | survived | —    |
| QuestionController |    153 | showQuestion | NonVoidMethodCallMutator      | removed call to org/mamute/auth/FacebookAuthService::getOauthUrl                           | survived | —    |
| QuestionController |    153 | showQuestion | NonVoidMethodCallMutator      | removed call to br/com/caelum/vraptor/Result::include                                      | survived | —    |
| QuestionController |    153 | showQuestion | NonVoidMethodCallMutator      | removed call to org/mamute/vraptor/Linker::get                                             | survived | —    |
| QuestionController |    164 | newQuestion  | VoidMethodCallMutator         | removed call to org/mamute/validators/AttachmentsValidator::validate                       | survived | —    |
| QuestionController |    171 | newQuestion  | VoidMethodCallMutator         | removed call to org/mamute/controllers/BrutalValidator::validate                           | survived | —    |
| QuestionController |    175 | newQuestion  | VoidMethodCallMutator         | removed call to org/mamute/controllers/QuestionController::questionForm                    | survived | —    |
| QuestionController |    178 | newQuestion  | VoidMethodCallMutator         | removed call to org/mamute/search/QuestionIndex::indexQuestion                             | survived | —    |
| QuestionController |    179 | newQuestion  | VoidMethodCallMutator         | removed call to org/mamute/model/Question::add                                             | survived | —    |
| QuestionController |    188 | newQuestion  | VoidMethodCallMutator         | removed call to javax/enterprise/event/Event::fire                                         | survived | —    |
| QuestionController |    189 | newQuestion  | InlineConstantMutator         | Substituted 0 with 1                                                                       | survived | —    |
| QuestionController |    244 | validate     | BooleanFalseReturnValsMutator | replaced boolean return with false for org/mamute/controllers/QuestionController::validate | survived | —    |
| QuestionController |    244 | validate     | BooleanTrueReturnValsMutator  | replaced boolean return with true for org/mamute/controllers/QuestionController::validate  | survived | —    |

## Survivors, read

Equivalent, nothing the app shows can tell them apart:

- 152–153: `facebookUrl` is included in the request but rendered by no
  JSP, and `linker` is only used to build it.
- 178 `indexQuestion`: `feature.solr=false` binds `NullQuestionIndex`.
- 189: the empty varargs of `messageFactory.build`; the quality reminder
  has no placeholder.
- 244 `validate`, either return value: `newQuestion` ignores it (167);
  `tagsValidator` reports a bad tag through the validator, which 175
  reads.

Omitted, the page prevents it:

- 171 `brutalValidator.validate`: the title and description carry native
  `minlength` (15 and 30), so a short post never leaves the browser.

Reachable, and still missing a case:

- 175 `onErrorUse(...).questionForm()`: select2 creates any new tag
  typed, so a tag outside `[a-zA-Z0-9-]` (`c#`) reaches TagsValidator's
  `illegal_char` and must re-render the form instead of saving.
- 188 `questionCreated.fire`: a user who ticks "receive all updates" in
  their profile becomes a watcher of every new question
  (SubscribeUsersToNewQuestion).
- 164, 179: attachments (`feature.inhouse.upload=true`): a duplicated file
  name is refused, and an uploaded file is linked to the question.
