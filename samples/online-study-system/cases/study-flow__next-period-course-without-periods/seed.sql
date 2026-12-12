-- The add-course page writes the first row when its period field is left
-- blank (the column is nullable); a free course, so selecting it, which
-- writes the second row, leaves the balance as it is. The id continues
-- the dump's AUTO_INCREMENT; the teacher and the student are the dump's.
INSERT INTO `course` (`id`, `name`, `teacher_id`, `period`, `price`) VALUES
  (9, '未定学时课', 25, NULL, 0);
INSERT INTO `student_course`
  (`course_id`, `student_id`, `progress`, `mark`, `has_exam`) VALUES
  (9, 24, 0, NULL, 0);
