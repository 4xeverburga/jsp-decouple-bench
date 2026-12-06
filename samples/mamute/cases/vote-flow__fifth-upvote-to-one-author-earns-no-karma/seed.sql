-- One author with five questions, as someone who asked five times
-- over the years. None has a vote: the moderator upvotes all five in
-- the flow. Moderator is the only user at first boot, id 1001.
-- Question and QuestionInformation reference each other.
SET FOREIGN_KEY_CHECKS = 0;
INSERT INTO `Users` (`id`, `confirmedEmail`, `createdAt`, `email`, `isBanned`, `isSubscribed`, `karma`, `moderator`, `name`, `nameLastTouchedAt`, `sluggedName`) VALUES
  (1002, 0, '2017-01-01 00:00:00', 'seed-author@bench.test', 0, 1, 10, 0, 'Seed Author', '2017-01-01 00:00:00', 'seed-author');
INSERT INTO `Tag` (`id`, `createdAt`, `description`, `name`, `usageCount`, `author_id`) VALUES
  (15, '2017-01-01 00:00:00', '', 'jsp', 5, 1002);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (206, 0, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 0, 0, 0, 1002, 207, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (207, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'question-one-on-decoupling-a-jsp-page-from-its-backend', 'NO_NEED_TO_APPROVE', 'Question one on decoupling a JSP page from its backend', 1002, 206);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (207, 15, 0);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (208, 0, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 0, 0, 0, 1002, 209, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (209, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'question-two-on-decoupling-a-jsp-page-from-its-backend', 'NO_NEED_TO_APPROVE', 'Question two on decoupling a JSP page from its backend', 1002, 208);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (209, 15, 0);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (210, 0, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 0, 0, 0, 1002, 211, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (211, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'question-three-on-decoupling-a-jsp-page-from-its-backend', 'NO_NEED_TO_APPROVE', 'Question three on decoupling a JSP page from its backend', 1002, 210);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (211, 15, 0);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (212, 0, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 0, 0, 0, 1002, 213, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (213, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'question-four-on-decoupling-a-jsp-page-from-its-backend', 'NO_NEED_TO_APPROVE', 'Question four on decoupling a JSP page from its backend', 1002, 212);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (213, 15, 0);
INSERT INTO `Question` (`id`, `answerCount`, `createdAt`, `lastUpdatedAt`, `invisible`, `views`, `voteCount`, `author_id`, `information_id`, `lastTouchedBy_id`) VALUES
  (214, 0, '2017-01-01 00:00:00', '2017-01-01 00:00:00', 0, 0, 0, 1002, 215, 1002);
INSERT INTO `QuestionInformation` (`id`, `comment`, `createdAt`, `description`, `ip`, `markedDescription`, `sluggedTitle`, `status`, `title`, `author_id`, `question_id`) VALUES
  (215, 'new question', '2017-01-01 00:00:00', 'I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?', '127.0.0.1', '<p>I have a legacy JSP page that renders questions server side. What is the recommended way to expose the same data through REST endpoints instead of rendering HTML on the server?</p>\n', 'question-five-on-decoupling-a-jsp-page-from-its-backend', 'NO_NEED_TO_APPROVE', 'Question five on decoupling a JSP page from its backend', 1002, 214);
INSERT INTO `QuestionInformation_Tag` (`QuestionInformation_id`, `tags_id`, `tag_order`) VALUES
  (215, 15, 0);
INSERT INTO `Question_Interactions` (`Question_id`, `userInteractions_id`) VALUES
  (206, 1002),
  (208, 1002),
  (210, 1002),
  (212, 1002),
  (214, 1002);
INSERT INTO `ReputationEvent` (`id`, `context_type`, `context_id`, `date`, `karmaReward`, `type`, `user_id`) VALUES
  (6, 'QUESTION', 206, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002),
  (7, 'QUESTION', 208, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002),
  (8, 'QUESTION', 210, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002),
  (9, 'QUESTION', 212, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002),
  (10, 'QUESTION', 214, '2017-01-01 00:00:00', 2, 'CREATED_QUESTION', 1002);
SET FOREIGN_KEY_CHECKS = 1;
