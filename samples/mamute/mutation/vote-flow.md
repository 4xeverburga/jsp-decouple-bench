# Mutation — vote-flow v7, PIT 1.30.2

**120/150 killed (80%)** (a fixed sample of 150 of 152); 0 non-viable, not counted.

Equivalent: 8

Killed mutants are in report.json. Below, every other one: a survivor is a case still missing or an equivalent mutant.

| class          |   line | method                 | operator                            | mutant                                                                                     | status      | by   |
|----------------|--------|------------------------|-------------------------------------|--------------------------------------------------------------------------------------------|-------------|------|
| VoteController |     74 | tryToVoteVotable       | NonVoidMethodCallMutator            | removed call to br/com/caelum/vraptor/Result::use                                          | no_coverage | —    |
| VoteController |     74 | tryToVoteVotable       | NonVoidMethodCallMutator            | removed call to br/com/caelum/vraptor/view/Results::http                                   | no_coverage | —    |
| VoteController |     74 | tryToVoteVotable       | VoidMethodCallMutator               | removed call to br/com/caelum/vraptor/view/HttpResult::sendError                           | no_coverage | —    |
| VoteController |     74 | tryToVoteVotable       | InlineConstantMutator               | Substituted 409 with 410                                                                   | no_coverage | —    |
| VoteController |     86 | tryToRemoveVoteVotable | NonVoidMethodCallMutator            | removed call to org/mamute/model/interfaces/Votable::getVoteCount                          | survived    | —    |
| VoteController |     88 | tryToRemoveVoteVotable | InlineConstantMutator               | Substituted 409 with 410                                                                   | no_coverage | —    |
| VoteController |     88 | tryToRemoveVoteVotable | NonVoidMethodCallMutator            | removed call to br/com/caelum/vraptor/view/Results::http                                   | no_coverage | —    |
| VoteController |     88 | tryToRemoveVoteVotable | NonVoidMethodCallMutator            | removed call to br/com/caelum/vraptor/Result::use                                          | no_coverage | —    |
| VoteController |     88 | tryToRemoveVoteVotable | VoidMethodCallMutator               | removed call to br/com/caelum/vraptor/view/HttpResult::sendError                           | no_coverage | —    |
| MassiveVote    |     26 | shouldCountKarma       | InlineConstantMutator               | Substituted 0 with 1                                                                       | survived    | —    |
| MassiveVote    |     27 | shouldCountKarma       | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                   | survived    | —    |
| MassiveVote    |     27 | shouldCountKarma       | NonVoidMethodCallMutator            | removed call to org/mamute/model/vote/MassiveVote::isExpired                               | survived    | —    |
| MassiveVote    |     28 | shouldCountKarma       | NonVoidMethodCallMutator            | removed call to java/util/List::remove                                                     | no_coverage | —    |
| MassiveVote    |     28 | shouldCountKarma       | InlineConstantMutator               | Substituted 0 with 1                                                                       | no_coverage | —    |
| MassiveVote    |     29 | shouldCountKarma       | NonVoidMethodCallMutator            | removed call to java/util/List::add                                                        | no_coverage | —    |
| MassiveVote    |     30 | shouldCountKarma       | BooleanFalseReturnValsMutator       | replaced boolean return with false for org/mamute/model/vote/MassiveVote::shouldCountKarma | no_coverage | —    |
| MassiveVote    |     30 | shouldCountKarma       | InlineConstantMutator               | Substituted 1 with 0                                                                       | no_coverage | —    |
| MassiveVote    |     35 | shouldCountKarma       | ConditionalsBoundaryMutator         | changed conditional boundary                                                               | survived    | —    |
| MassiveVote    |     35 | shouldCountKarma       | NonVoidMethodCallMutator            | removed call to java/util/List::size                                                       | survived    | —    |
| MassiveVote    |     35 | shouldCountKarma       | RemoveConditionalMutator_ORDER_IF   | removed conditional - replaced comparison check with true                                  | survived    | —    |
| MassiveVote    |     50 | isExpired              | NonVoidMethodCallMutator            | removed call to org/joda/time/DateTime::isBefore                                           | survived    | —    |
| MassiveVote    |     50 | isExpired              | BooleanFalseReturnValsMutator       | replaced boolean return with false for org/mamute/model/vote/MassiveVote::isExpired        | survived    | —    |
| VotingMachine  |     41 | register               | NonVoidMethodCallMutator            | removed call to org/mamute/model/User::getId                                               | survived    | —    |
| VotingMachine  |     41 | register               | NonVoidMethodCallMutator            | removed call to java/lang/Long::equals                                                     | survived    | —    |
| VotingMachine  |     41 | register               | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                   | survived    | —    |
| VotingMachine  |     66 | register               | InlineConstantMutator               | Substituted -5 with -4                                                                     | survived    | —    |
| VotingMachine  |     76 | unRegister             | RemoveConditionalMutator_EQUAL_ELSE | removed conditional - replaced equality check with false                                   | survived    | —    |
| VotingMachine  |     76 | unRegister             | NonVoidMethodCallMutator            | removed call to org/mamute/model/User::getId                                               | survived    | —    |
| VotingMachine  |     76 | unRegister             | NonVoidMethodCallMutator            | removed call to java/lang/Long::equals                                                     | survived    | —    |
| VotingMachine  |     85 | unRegister             | RemoveConditionalMutator_EQUAL_IF   | removed conditional - replaced equality check with true                                    | survived    | —    |

## Survivors, read

Of the 30 not killed, 28 cannot be told apart from the app's own pages;
on the other 122, 120 are killed (98%).

Omitted, the page prevents it:

- 41, 74, 76, 88 (14 mutants): the 409 for a vote on one's own question.
  `links-behaviour.js` swaps the author's click on an `author-cant`
  arrow for an error popup, so no request leaves.
- 85 `if (previous != null)` in `unRegister`, forced true: the widget
  sends a removal only from a highlighted arrow, that is with a stored
  vote.

Unreachable in a fresh stack:

- 28–30 (5 mutants): MassiveVote's path for a fifth vote whose oldest
  vote is over a day old. Its list lives in the app's memory and starts
  empty with each stack, so every vote in it is minutes old.

Equivalent:

- 26 `get(0)` made `get(1)`, 27 `isExpired` removed or forced false, 50
  `isBefore` removed or `isExpired` forced false (5 mutants): with every
  vote in the list minutes old, none is expired whichever is read.
- 35 `votes.size() < 4` with its boundary changed, forced true, or its
  `size()` removed (3 mutants): the list never holds more than four, so
  the `throw` after it cannot be reached and the branch is always taken.

Reachable, and still missing a case:

- 66 `voteCount <= -5` made `<= -4`: a downvote that brings a question
  to -4 must leave it visible; no case stops at -4.
- 86 the count a removal returns: every removal case ends at 0, which is
  also what the mutant's missing count serializes as. A removal that
  leaves other users' votes standing (a seeded question at 2, the
  moderator taking theirs back to 1) would tell them apart.
