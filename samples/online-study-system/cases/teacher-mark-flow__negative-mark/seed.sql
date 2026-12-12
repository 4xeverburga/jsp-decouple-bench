-- The study page and the exam page write this: 小明 has gone through
-- all 20 periods of course 1 and submitted its exam, and is not marked.
UPDATE `student_course` SET `progress` = 20, `has_exam` = 1
WHERE `course_id` = 1 AND `student_id` = 24;
