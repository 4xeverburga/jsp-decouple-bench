-- A question of a seeded author that the moderator upvoted weeks ago:
-- count 1, the author's +5 recorded, and the moderator's last upvote
-- is that one.
-- The moderator last upvoted long ago, as one who has not voted for
-- weeks: the question page then asks them to upvote more
-- (User.isVotingEnough, one week).
UPDATE `Users` SET `lastUpvote` = '2017-01-01 00:00:00' WHERE `id` = 1001;
SET FOREIGN_KEY_CHECKS = 0;
INSERT INTO `Users` (`id`, `confirmedEmail`, `createdAt`, `email`, `isBanned`, `isSubscribed`, `karma`, `moderator`, `name`, `nameLastTouchedAt`, `sluggedName`) VALUES
  (1002, 0, '2017-01-01 00:00:00', 'seed-author@bench.test', 0, 1, 7, 0, 'Seed Author', '2017-01-01 00:00:00', 'seed-author');
INSERT INTO `Tag` (`id`, `createdAt`, `description`, `name`, `usageCount`, `author_id`) VALUES
  (15, '2017-01-01 00:00:00', '', 'jsp', 1, 1002);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (206, 0, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 0, 1, 1, 1002, 207, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (207, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'how-do-i-decouple-a-jsp-frontend-from-its-backend', 'NO_NEED_TO_APPROVE', 'How do I decouple a JSP frontend from its backend?', 1002, 206);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (207, 15, 0);
INSERT INTO `Vote` (`id`, `createdAt`, `lastUpdatedAt`, `type`, `author_id`) VALUES
  (6, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 'UP', 1001);
INSERT INTO `Question_Votes` (`Question_id`, `votes_id`) VALUES
  (206, 6);
INSERT INTO `Question_Interactions` (`Question_id`, `userInteractions_id`) VALUES
  (206, 1001), (206, 1002);
INSERT INTO `ReputationEvent` (`id`, `context_type`, `context_id`, `date`, `karmaReward`, `type`, `user_id`) VALUES
  (6, 'QUESTION', 206, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002),
  (7, 'QUESTION', 206, '2017-01-01 00:00:00', 5, 'QUESTION_UPVOTE', 1002);
SET FOREIGN_KEY_CHECKS = 1;
