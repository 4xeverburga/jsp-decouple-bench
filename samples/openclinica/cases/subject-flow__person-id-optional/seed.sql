-- Person ID optional.
-- The Update Study page writes this row of study_parameter_value
-- for the Default Study (id 1).
UPDATE study_parameter_value SET value = 'optional'
WHERE study_id = 1 AND parameter = 'subjectPersonIdRequired';
