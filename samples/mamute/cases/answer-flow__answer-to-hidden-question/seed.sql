-- A question four trusted users have already downvoted, as a question the
-- community keeps rejecting: voteCount -4, each voter holding the 100 karma
-- permission.rule.vote_down asks for (102 after the -2 its downvote cost).
-- The seeded moderator's downvote will be the fifth. Moderator is the only
-- user at first boot (DefaultAdminCreator), id 1001.
-- lastUpdatedAt is NOW(): a question nobody touched for a month takes 100
-- karma to answer (InactiveQuestionRequiresMoreKarmaRule), which a user
-- who just signed up does not have. No page of this flow renders it and
-- the delta ignores it.
-- Question and QuestionInformation reference each other.
SET FOREIGN_KEY_CHECKS = 0;
INSERT INTO `Users` (`id`, `confirmedEmail`, `createdAt`, `email`, `isBanned`, `isSubscribed`, `karma`, `moderator`, `name`, `nameLastTouchedAt`, `sluggedName`) VALUES
  (1002, 0, '2017-01-01 00:00:00', 'seed-author@bench.test', 0, 1, -6, 0, 'Seed Author', '2017-01-01 00:00:00', 'seed-author'),
  (1003, 0, '2017-01-01 00:00:00', 'seed-voter-1@bench.test', 0, 1, 102, 0, 'Seed Voter One', '2017-01-01 00:00:00', 'seed-voter-one'),
  (1004, 0, '2017-01-01 00:00:00', 'seed-voter-2@bench.test', 0, 1, 102, 0, 'Seed Voter Two', '2017-01-01 00:00:00', 'seed-voter-two'),
  (1005, 0, '2017-01-01 00:00:00', 'seed-voter-3@bench.test', 0, 1, 102, 0, 'Seed Voter Three', '2017-01-01 00:00:00', 'seed-voter-three'),
  (1006, 0, '2017-01-01 00:00:00', 'seed-voter-4@bench.test', 0, 1, 102, 0, 'Seed Voter Four', '2017-01-01 00:00:00', 'seed-voter-four');
INSERT INTO `Tag` (`id`, `createdAt`, `description`, `name`, `usageCount`, `author_id`) VALUES
  (15, '2017-01-01 00:00:00', '', 'jsp', 1, 1002);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (206, 0, '2017-01-01 00:00:00', NOW(), 0, 4, -4, 1002, 207, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (207, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'how-do-i-decouple-a-jsp-frontend-from-its-backend', 'NO_NEED_TO_APPROVE', 'How do I decouple a JSP frontend from its backend?', 1002, 206);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (207, 15, 0);
INSERT INTO `Vote` (`id`, `createdAt`, `lastUpdatedAt`, `type`, `author_id`) VALUES
  (6, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 'DOWN', 1003),
  (7, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 'DOWN', 1004),
  (8, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 'DOWN', 1005),
  (9, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 'DOWN', 1006);
INSERT INTO `Question_Votes` (`Question_id`, `votes_id`) VALUES
  (206, 6), (206, 7), (206, 8), (206, 9);
INSERT INTO `Question_Interactions` (`Question_id`, `userInteractions_id`) VALUES
  (206, 1002), (206, 1003), (206, 1004), (206, 1005), (206, 1006);
INSERT INTO `ReputationEvent` (`id`, `context_type`, `context_id`, `date`, `karmaReward`, `type`, `user_id`) VALUES
  (6, 'QUESTION', 206, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002),
  (7, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'QUESTION_DOWNVOTE', 1002),
  (8, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'DOWNVOTED_SOMETHING', 1003),
  (9, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'QUESTION_DOWNVOTE', 1002),
  (10, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'DOWNVOTED_SOMETHING', 1004),
  (11, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'QUESTION_DOWNVOTE', 1002),
  (12, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'DOWNVOTED_SOMETHING', 1005),
  (13, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'QUESTION_DOWNVOTE', 1002),
  (14, 'QUESTION', 206, '2017-01-01 00:00:00', -2, 'DOWNVOTED_SOMETHING', 1006);
SET FOREIGN_KEY_CHECKS = 1;
