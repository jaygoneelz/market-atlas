-- market accounts: companies that won public construction work in the window, plus everything the CRM resolved to
with winners as (
    select company_number, count(distinct ocid) as awards, sum(attributed_value_gbp) as awarded_value_gbp,
           count(distinct case when value_basis = 'shared' then ocid end) as shared_awards,
           count(distinct case when value_basis = 'missing' then ocid end) as awards_without_value
    from {{ ref('fct_awards') }} where band = 'auto' and not placeholder_supplier group by 1
),
crm as (
    select company_number, count(*) as crm_records, max(confidence) as best_crm_confidence
    from {{ ref('stg_crm_accounts') }} where band in ('auto', 'review') group by 1
),
ids as (select company_number from winners union select company_number from crm)
select
    c.company_number,
    c.name,
    c.postcode,
    c.itl1,
    c.sic_1,
    c.status,
    coalesce(w.awards, 0) as awards,
    w.awarded_value_gbp,
    coalesce(w.shared_awards, 0) as shared_awards,
    coalesce(w.awards_without_value, 0) as awards_without_value,
    coalesce(crm.crm_records, 0) as crm_records,
    crm.crm_records is not null as in_crm,
    crm.best_crm_confidence
from ids
join {{ ref('stg_companies') }} c using (company_number)
left join winners w using (company_number)
left join crm using (company_number)
