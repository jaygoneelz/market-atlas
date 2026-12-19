-- tender notices carry buyer contact names, emails and phones; none of them may reach the cleaned data
select column_name
from information_schema.columns
where table_name in ('stg_projects', 'stg_award_suppliers', 'fct_awards')
  and (column_name ilike '%email%' or column_name ilike '%telephone%' or column_name ilike '%contact%')
