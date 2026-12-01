-- The Define Study Event page writes this row for the Default Study (id 1):
-- one scheduled event definition, Screening.
INSERT INTO study_event_definition
  (study_id, name, description, repeating, type, category, owner_id,
   status_id, date_created, ordinal, oc_oid)
VALUES (1, 'Screening', '', false, 'scheduled', '', 1, 1, '2026-01-01', 1,
        'SE_SCREENING');
-- The location of a scheduled event is required. The Update Study page
-- writes this row of study_parameter_value for the Default Study, which
-- the dump does not carry yet (its value is otherwise read as not_used).
INSERT INTO study_parameter_value (study_id, value, parameter)
VALUES (1, 'required', 'eventLocationRequired');
