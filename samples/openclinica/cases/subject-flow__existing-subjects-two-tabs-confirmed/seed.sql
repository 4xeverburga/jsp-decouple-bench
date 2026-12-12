-- The Create Study page and the Add Subject page write these rows: a second
-- study, Other Study (id 2), with two subjects enrolled in it. The first
-- has no sex and no date of birth: the Add Subject page of a study that
-- asks for neither leaves them so. The second is male, born 15-Mar-1990.
INSERT INTO study
  (study_id, unique_identifier, secondary_identifier, name, summary,
   date_created, owner_id, type_id, status_id, principal_investigator,
   protocol_type, oc_oid)
VALUES (2, 'other-study', 'other-study', 'Other Study', '', '2026-01-01', 1, 1,
        1, 'default', 'observational', 'S_OTHERSTU');
SELECT setval('study_study_id_seq', 2, true);
INSERT INTO subject
  (status_id, date_of_birth, gender, unique_identifier, date_created,
   owner_id, dob_collected)
VALUES (1, NULL, ' ', 'PERSON-BENCH-001', '2026-01-01', 1, false);
INSERT INTO subject
  (status_id, date_of_birth, gender, unique_identifier, date_created,
   owner_id, dob_collected)
VALUES (1, '1990-03-15', 'm', 'PERSON-BENCH-002', '2026-01-01', 1, true);
INSERT INTO study_subject
  (label, secondary_label, subject_id, study_id, status_id,
   enrollment_date, date_created, owner_id, oc_oid)
SELECT 'OTHER-001', '', subject_id, 2, 1, '2026-01-01', '2026-01-01', 1,
       'SS_OTHER001'
FROM subject WHERE unique_identifier = 'PERSON-BENCH-001';
INSERT INTO study_subject
  (label, secondary_label, subject_id, study_id, status_id,
   enrollment_date, date_created, owner_id, oc_oid)
SELECT 'OTHER-002', '', subject_id, 2, 1, '2026-01-01', '2026-01-01', 1,
       'SS_OTHER002'
FROM subject WHERE unique_identifier = 'PERSON-BENCH-002';
