-- Study subject IDs generated, not editable.
-- The Update Study page writes this row of study_parameter_value
-- for the Default Study (id 1).
UPDATE study_parameter_value SET value = 'auto non-editable'
WHERE study_id = 1 AND parameter = 'subjectIdGeneration';
