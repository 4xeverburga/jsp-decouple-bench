-- Date of birth not collected.
-- The Update Study page writes this row of study_parameter_value
-- for the Default Study (id 1).
UPDATE study_parameter_value SET value = '3'
WHERE study_id = 1 AND parameter = 'collectDob';
