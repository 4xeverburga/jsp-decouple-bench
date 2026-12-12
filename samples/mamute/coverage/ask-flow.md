# Coverage — `ask-flow` (mamute)

## 1. Handler coverage (claim vs. execution)

**2/2 slice handlers driven and verified.**

### `org.mamute.controllers.QuestionController`

| handler               | slice   | claimed by                  | executed by                                                                                                                                                                                                                                                                                                                | status            |
|-----------------------|---------|-----------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------|
| `showQuestion`        | yes     | ask-flow__question-creation | answer-flow__answer-appears, answer-flow__moderator-answers-own-question, ask-flow__question-creation, ask-flow__question-shows-my-votes, ask-flow__question-without-watching, ask-flow__removed-question-not-found, ask-flow__upvote-banner-for-idle-voter, ask-flow__wrong-slug-redirects                                | verified          |
| `newQuestion`         | yes     | ask-flow__question-creation | answer-flow__answer-appears, answer-flow__moderator-answers-own-question, ask-flow__illegal-tag-refused, ask-flow__question-creation, ask-flow__question-shows-my-votes, ask-flow__question-without-watching, ask-flow__removed-question-not-found, ask-flow__upvote-banner-for-idle-voter, ask-flow__wrong-slug-redirects | verified          |
| `questionForm`        |         | —                           | answer-flow__answer-appears, answer-flow__moderator-answers-own-question, ask-flow__illegal-tag-refused, ask-flow__question-creation, ask-flow__question-shows-my-votes, ask-flow__question-without-watching, ask-flow__removed-question-not-found, ask-flow__upvote-banner-for-idle-voter, ask-flow__wrong-slug-redirects | outside the slice |
| `questionEditForm`    |         | —                           | —                                                                                                                                                                                                                                                                                                                          | outside the slice |
| `edit`                |         | —                           | —                                                                                                                                                                                                                                                                                                                          | outside the slice |
| `showVoteInformation` |         | —                           | —                                                                                                                                                                                                                                                                                                                          | outside the slice |
| `deleteQuestion`      |         | —                           | —                                                                                                                                                                                                                                                                                                                          | outside the slice |
| `deleteQuestionFully` |         | —                           | —                                                                                                                                                                                                                                                                                                                          | outside the slice |

## 2. Line and branch coverage (JaCoCo, per case)

Slice = the lines of the slice's handlers; controller = the whole source file. Branches over several cases are a lower bound.

### `QuestionController`

| case                                        | slice lines   | slice branches   | controller lines   | controller branches   |
|---------------------------------------------|---------------|------------------|--------------------|-----------------------|
| ask-flow__illegal-tag-refused               | 22% (10/45)   | 0% (0/6)         | 12% (13/104)       | 0% (0/18)             |
| ask-flow__question-creation                 | 98% (44/45)   | 50% (3/6)        | 47% (49/104)       | 22% (4/18)            |
| ask-flow__question-without-watching         | 96% (43/45)   | 50% (3/6)        | 46% (48/104)       | 22% (4/18)            |
| ask-flow__removed-question-not-found        | 100% (45/45)  | 67% (4/6)        | 48% (50/104)       | 28% (5/18)            |
| ask-flow__upvote-banner-for-idle-voter      | 98% (44/45)   | 67% (4/6)        | 47% (49/104)       | 28% (5/18)            |
| answer-flow__answer-appears                 | 98% (44/45)   | 50% (3/6)        | 47% (49/104)       | 22% (4/18)            |
| answer-flow__moderator-answers-own-question | 98% (44/45)   | 50% (3/6)        | 47% (49/104)       | 22% (4/18)            |
| ask-flow__question-shows-my-votes           | 98% (44/45)   | 50% (3/6)        | 47% (49/104)       | 22% (4/18)            |
| ask-flow__wrong-slug-redirects              | 98% (44/45)   | 50% (3/6)        | 50% (52/104)       | 28% (5/18)            |
| **all cases**                               | 100% (45/45)  | 83% (5/6)        | 51% (53/104)       | 39% (7/18)            |

App lines executed per case: ask-flow__illegal-tag-refused 26% (1475/5641), ask-flow__question-creation 30% (1682/5641), ask-flow__question-without-watching 30% (1666/5641), ask-flow__removed-question-not-found 33% (1864/5641), ask-flow__upvote-banner-for-idle-voter 31% (1736/5641), answer-flow__answer-appears 35% (1958/5641), answer-flow__moderator-answers-own-question 32% (1801/5641), ask-flow__question-shows-my-votes 36% (2055/5641), ask-flow__wrong-slug-redirects 30% (1686/5641)
