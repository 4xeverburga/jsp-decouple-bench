-- The Create Subject Group Class page writes these rows for the Default
-- Study (id 1): a Required class (Treatment arm) and an Optional one
-- (Cohort), each with two groups.
INSERT INTO study_group_class
  (name, study_id, owner_id, date_created, group_class_type_id, status_id,
   subject_assignment)
VALUES ('Treatment arm', 1, 1, '2026-01-01', 1, 1, 'Required');
INSERT INTO study_group (name, description, study_group_class_id)
SELECT g.name, g.description, c.study_group_class_id
FROM study_group_class c,
  (VALUES ('Drug', 'Active drug'), ('Placebo', 'Placebo')) AS g(name, description)
WHERE c.name = 'Treatment arm';
INSERT INTO study_group_class
  (name, study_id, owner_id, date_created, group_class_type_id, status_id,
   subject_assignment)
VALUES ('Cohort', 1, 1, '2026-01-01', 4, 1, 'Optional');
INSERT INTO study_group (name, description, study_group_class_id)
SELECT g.name, g.description, c.study_group_class_id
FROM study_group_class c,
  (VALUES ('Cohort A', 'First cohort'), ('Cohort B', 'Second cohort')) AS g(name, description)
WHERE c.name = 'Cohort';
