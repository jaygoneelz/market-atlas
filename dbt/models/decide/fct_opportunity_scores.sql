-- One row per opportunity: an award won by a known company (sell to the winner) or an open tender (back a bidder).
-- score = potential_gbp x p_win x relevance, every input documented in the seeds and docs/assumptions.md
with rel as (select * from {{ ref('int_project_relevance') }}),
proj as (select * from {{ ref('int_projects') }} where duplicate_of is null),
typical as (
    -- median single-holder value per CPV group, used where a value is missing, shared or suspect
    select r.cpv_group, median(p.value_gbp) as median_value
    from proj p join rel r using (ocid)
    where p.value_gbp > 0 and p.value_gbp < {{ var('suspect_value_gbp') }}
    group by 1
),
awards as (
    select ocid, company_number, sum(attributed_value_gbp) as value_gbp,
           bool_and(value_basis in ('award', 'project')) as value_known,
           max(confidence) as match_confidence
    from {{ ref('fct_awards') }}
    where band = 'auto' and not placeholder_supplier and company_number is not null
    group by 1, 2
),
tenders as (
    select ocid, cast(null as varchar) as company_number,
           case when value_gbp < {{ var('suspect_value_gbp') }} then value_gbp end as value_gbp,
           value_gbp is not null and value_gbp < {{ var('suspect_value_gbp') }} as value_known,
           cast(null as double) as match_confidence
    from proj
    where stage = 'tender'
      and (tender_deadline is null
           or tender_deadline >= cast('{{ var("as_of") }}' as date) - to_days(cast({{ assumption('open_tender_grace_days') }} as integer)))
),
crm_rel as (
    -- both fields from the same CRM account: the most confident match, ties by account id
    select company_number,
           first(relationship order by confidence desc, crm_account_id) as relationship,
           first(owner_rep_id order by confidence desc, crm_account_id) as owner_rep_id
    from {{ ref('stg_crm_accounts') }}
    where band in ('auto', 'review')
    group by 1
),
opps as (
    select 'award' as kind, * from awards
    union all
    select 'tender', * from tenders
),
rates as (select tier, win_rate from {{ ref('int_win_rates') }}),
scored as (
    select
        o.kind || ':' || o.ocid || coalesce(':' || o.company_number, '') as opp_key,
        o.kind,
        o.ocid,
        o.company_number,
        o.match_confidence,
        p.title,
        p.buyer_name,
        p.itl1,
        coalesce(p.delivery_postcode, p.buyer_postcode) as location_postcode,
        p.tender_deadline,
        p.notice_url,
        r.cpv_main,
        r.cpv_group,
        r.best_product_line,
        r.relevance,
        r.cpv_relevance,
        r.text_relevance,
        r.generic_cpv,
        r.cpv_text_mismatch,
        regexp_matches(lower(coalesce(p.title, '') || ' ' || coalesce(p.description, '')),
                       '\bframework\b|dynamic purchasing|\bdps\b') as is_framework,
        coalesce(case when o.value_known then o.value_gbp end, t.median_value) as notice_value_gbp,
        t.median_value as group_median_value_gbp,
        case when o.value_known and o.value_gbp is not null then 'reported' else 'estimated' end as value_status,
        r.materials_share,
        c.relationship is not null as in_crm,
        coalesce(c.relationship, 'not_in_crm') as relationship,
        c.owner_rep_id,
        case
            when o.kind = 'tender' then (select win_rate from rates where tier = 'all') * {{ assumption('tender_stage_factor') }}
            when c.relationship is not null then (select win_rate from rates where tier = c.relationship)
            else (select win_rate from rates where tier = 'none') * {{ assumption('not_in_crm_factor') }}
        end as p_win_raw
    from opps o
    join proj p using (ocid)
    join rel r using (ocid)
    left join typical t on t.cpv_group = r.cpv_group
    left join crm_rel c on c.company_number = o.company_number
)
select
    *,
    value_gbp * materials_share as potential_gbp,
    least(p_win_raw, {{ assumption('p_win_cap') }}) as p_win,
    value_gbp * materials_share * relevance as market_potential_gbp,
    value_gbp * materials_share * least(p_win_raw, {{ assumption('p_win_cap') }}) * relevance as score,
    notice_value_gbp >= {{ assumption('value_check_gbp') }} as value_check
from (
    select *, notice_value_gbp * case when is_framework then {{ assumption('framework_value_factor') }} else 1 end as value_gbp
    from scored
)
where value_gbp is not null and relevance > 0
