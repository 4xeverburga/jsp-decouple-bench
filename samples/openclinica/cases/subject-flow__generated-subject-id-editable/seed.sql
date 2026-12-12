-- Study subject IDs generated, editable.
-- The Update Study page writes this row of study_parameter_value
-- for the Default Study (id 1).
UPDATE study_parameter_value SET value = 'auto editable'
WHERE study_id = 1 AND parameter = 'subjectIdGeneration';
