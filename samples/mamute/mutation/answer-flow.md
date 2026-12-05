# Mutation — answer-flow v9, PIT 1.30.2

**57/65 killed (88%)**; 0 non-viable, not counted.

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

|   line | method       | operator                 | mutant                                                                       | status      | by   |
|--------|--------------|--------------------------|------------------------------------------------------------------------------|-------------|------|
|     86 | newAnswer    | VoidMethodCallMutator    | removed call to org/mamute/model/Answer::add                                 | survived    | —    |
|    104 | newAnswer    | NonVoidMethodCallMutator | removed call to org/mamute/validators/AnsweredByValidator::onErrorRedirectTo | no_coverage | —    |
|    104 | newAnswer    | VoidMethodCallMutator    | removed call to org/mamute/controllers/QuestionController::showQuestion      | no_coverage | —    |
|    104 | newAnswer    | NonVoidMethodCallMutator | removed call to org/mamute/model/Question::getSluggedTitle                   | no_coverage | —    |
|    152 | showQuestion | VoidMethodCallMutator    | removed call to org/mamute/controllers/QuestionController::showQuestion      | survived    | —    |
|    153 | showQuestion | NonVoidMethodCallMutator | removed call to br/com/caelum/vraptor/Result::include                        | survived    | —    |
|    153 | showQuestion | NonVoidMethodCallMutator | removed call to org/mamute/auth/FacebookAuthService::getOauthUrl             | survived    | —    |
|    153 | showQuestion | NonVoidMethodCallMutator | removed call to org/mamute/vraptor/Linker::get                               | survived    | —    |

## Survivors, read

Equivalent:

- 152–153: `facebookUrl` is included but rendered by no JSP.

Omitted, the page prevents it:

- 104 (no coverage): AnsweredByValidator's refusal. `canAnswer.tag`
  applies the same rules and hides the form from an author without karma
  and from a user who already answered.

Reachable, and still missing a case:

- 86 `answer.add(attachments)`: an answer with an uploaded file
  (`feature.inhouse.upload=true`).
