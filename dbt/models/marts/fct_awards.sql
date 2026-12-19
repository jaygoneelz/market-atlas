-- Framework awards list many suppliers against one ceiling value; giving each supplier the full value
-- inflates totals enormously, so value is only attributed where one supplier holds it
with base as (
select
    s.supplier_key,
    s.ocid,
    s.award_id,
    p.title,
    p.buyer_name,
    p.buyer_name_norm,
    p.cpv_main,
    p.itl1 as project_itl1,
    p.regime,
    s.award_date,
    s.award_published,
    date_diff('day', s.award_date, s.award_published) as publication_lag_days,
    s.award_value,
    p.value_gbp as project_value_gbp,
    s.supplier_name,
    s.supplier_postcode,
    s.coh_number is not null as supplier_has_id,
    s.company_number,
    s.match_method,
    s.confidence,
    s.band,
    s.ambiguous,
    p.notice_url
from {{ ref('stg_award_suppliers') }} s
join {{ ref('int_projects') }} p using (ocid)
where p.duplicate_of is null
),
flagged as (
    select
        *,
        -- buyers sometimes type a sentence instead of a supplier ("This contract was awarded to 34 suppliers")
        regexp_matches(lower(trim(supplier_name)),
            '^(not applicable|n/?a|tbc|various|multiple suppliers?)$|awarded to [0-9]+ suppliers|(see|refer to|available on).*contracts finder|full list of')
            as placeholder_supplier
    from base
)

select
    *,
    count(*) over (partition by ocid, award_id) as suppliers_on_award,
    count(*) over (partition by ocid) as suppliers_on_project,
    case
        when coalesce(award_value, project_value_gbp) >= {{ var('suspect_value_gbp') }} then null
        when award_value is not null and count(*) over (partition by ocid, award_id) = 1 then award_value
        when count(*) over (partition by ocid) = 1 then project_value_gbp
    end as attributed_value_gbp,
    case
        when placeholder_supplier then 'placeholder'
        when coalesce(award_value, project_value_gbp) >= {{ var('suspect_value_gbp') }} then 'suspect'
        when award_value is not null and count(*) over (partition by ocid, award_id) = 1 then 'award'
        when count(*) over (partition by ocid) = 1 and project_value_gbp is not null then 'project'
        when count(*) over (partition by ocid) > 1 then 'shared'
        else 'missing'
    end as value_basis
from flagged
