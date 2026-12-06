-- One author with one question and no votes, as someone who asked once
-- some time ago. The moderator votes on it in the flow. Moderator is the
-- only user at first boot, id 1001.
-- Question and QuestionInformation reference each other.
SET FOREIGN_KEY_CHECKS = 0;
INSERT INTO `Users` (`id`, `confirmedEmail`, `createdAt`, `email`, `isBanned`, `isSubscribed`, `karma`, `moderator`, `name`, `nameLastTouchedAt`, `sluggedName`) VALUES
  (1002, 0, '2017-01-01 00:00:00', 'seed-author@bench.test', 0, 1, 10, 0, 'Seed Author', '2017-01-01 00:00:00', 'seed-author');
INSERT INTO `Tag` (`id`, `createdAt`, `description`, `name`, `usageCount`, `author_id`) VALUES
  (15, '2017-01-01 00:00:00', '', 'jsp', 1, 1002);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (206, 0, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 0, 0, 0, 1002, 207, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (207, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'question-one-on-decoupling-a-jsp-page-from-its-backend', 'NO_NEED_TO_APPROVE', 'Question one on decoupling a JSP page from its backend', 1002, 206);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (207, 15, 0);
INSERT INTO `Question_Interactions` (`Question_id`, `userInteractions_id`) VALUES
  (206, 1002);
INSERT INTO `ReputationEvent` (`id`, `context_type`, `context_id`, `date`, `karmaReward`, `type`, `user_id`) VALUES
  (6, 'QUESTION', 206, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002);
SET FOREIGN_KEY_CHECKS = 1;
