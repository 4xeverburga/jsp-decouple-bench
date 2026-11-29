-- The Create Site page writes these rows: two sites of the Default Study
-- (id 2 and 3, with the study's parameters and the admin's role at each),
-- and the admin works at North Site.
INSERT INTO study
  (study_id, parent_study_id, unique_identifier, secondary_identifier, name,
   summary, date_created, owner_id, type_id, status_id,
   principal_investigator, protocol_type, oc_oid)
VALUES
  (2, 1, 'site-north', 'site-north', 'North Site', '', '2026-01-01', 1, 1, 1,
   'default', 'observational', 'S_SITENORT'),
  (3, 1, 'site-south', 'site-south', 'South Site', '', '2026-01-01', 1, 1, 1,
   'default', 'observational', 'S_SITESOUT');
SELECT setval('study_study_id_seq', 3, true);
INSERT INTO study_parameter_value (study_id, value, parameter)
SELECT s.study_id, p.value, p.parameter
FROM study_parameter_value p, study s
WHERE p.study_id = 1 AND s.parent_study_id = 1;
INSERT INTO study_user_role
  (role_name, study_id, status_id, owner_id, date_created, user_name)
VALUES ('Investigator', 2, 1, 1, '2026-01-01', 'root'),
       ('Investigator', 3, 1, 1, '2026-01-01', 'root');
UPDATE user_account SET active_study = 2 WHERE user_name = 'root';
