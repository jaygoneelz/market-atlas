-- synthetic CRM: one row per CRM account with the data-quality problems found in it
with acc as (select * from {{ ref('stg_crm_accounts') }}),
dupes as (
    select company_number, count(*) as n from acc where band in ('auto', 'review') group by 1 having count(*) > 1
),
opps as (
    select crm_account_id,
           count(*) filter (where stage not in ('won', 'lost')) as open_opps,
           count(*) filter (where stage not in ('won', 'lost')
                             and last_updated < cast('{{ var("as_of") }}' as date) - interval '{{ var("stale_days") }} days') as stale_open_opps,
           count(*) filter (where value_gbp is null) as opps_missing_value
    from {{ ref('stg_crm_opportunities') }} group by 1
),
contacts as (select crm_account_id, count(*) as contacts from {{ ref('stg_crm_contacts') }} group by 1)
select
    acc.crm_account_id,
    acc.account_name,
    acc.company_number,
    acc.band,
    acc.confidence,
    acc.postcode is null as missing_postcode,
    acc.owner_rep_id is null as missing_owner,
    acc.band = 'no_match' as no_register_match,
    d.company_number is not null as duplicate_company,
    coalesce(o.open_opps, 0) as open_opps,
    coalesce(o.stale_open_opps, 0) as stale_open_opps,
    coalesce(o.opps_missing_value, 0) as opps_missing_value,
    coalesce(c.contacts, 0) as contacts
from acc
left join dupes d using (company_number)
left join opps o using (crm_account_id)
left join contacts c using (crm_account_id)
