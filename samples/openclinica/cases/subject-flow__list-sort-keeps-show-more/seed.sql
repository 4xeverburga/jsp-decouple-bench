-- The Add Subject page writes these rows: 2 subjects enrolled in
-- the Default Study (id 1).
INSERT INTO subject
  (status_id, date_of_birth, gender, unique_identifier, date_created,
   owner_id, dob_collected)
VALUES (1, '1990-03-11', 'm', 'PERSON-SEED-001', '2026-01-01', 1, true);
INSERT INTO study_subject
  (label, secondary_label, subject_id, study_id, status_id,
   enrollment_date, date_created, owner_id, oc_oid)
SELECT 'SUBJ-SEED-001', '', subject_id, 1, 1, '2026-01-01', '2026-01-01', 1,
       'SS_SEED001'
FROM subject WHERE unique_identifier = 'PERSON-SEED-001';
INSERT INTO subject
  (status_id, date_of_birth, gender, unique_identifier, date_created,
   owner_id, dob_collected)
VALUES (1, '1990-03-12', 'm', 'PERSON-SEED-002', '2026-01-01', 1, true);
INSERT INTO study_subject
  (label, secondary_label, subject_id, study_id, status_id,
   enrollment_date, date_created, owner_id, oc_oid)
SELECT 'SUBJ-SEED-002', '', subject_id, 1, 1, '2026-01-01', '2026-01-01', 1,
       'SS_SEED002'
FROM subject WHERE unique_identifier = 'PERSON-SEED-002';
