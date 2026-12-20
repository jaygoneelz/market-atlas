-- per buyer: how complete is what they publish? Every component is a share in [0, 1]
with p as (select * from {{ ref('int_projects') }} where duplicate_of is null),
a as (select * from {{ ref('fct_awards') }}),
per_buyer as (
    select
        p.buyer_name_norm,
        max(trim(regexp_replace(p.buyer_name, '\s+', ' ', 'g'))) as buyer_name,  -- deterministic pick; mixed case sorts after capitals
        count(*) as notices,
        count(*) filter (where p.stage = 'award') as awarded,
        avg((p.value_status = 'reported')::int) as share_with_value,
        avg((p.itl1_source <> 'unknown')::int) as share_located,
        count(*) filter (
            where p.stage = 'tender'
              and p.tender_deadline < cast('{{ var("as_of") }}' as date) - interval '{{ var("award_overdue_days") }} days'
        ) as tenders_overdue_award,
        count(*) filter (where p.stage = 'tender' and p.tender_deadline is not null) as tenders_with_deadline
    from p group by 1
),
supp as (
    select buyer_name_norm, avg(supplier_has_id::int) as share_suppliers_with_id,
           median(publication_lag_days) filter (where publication_lag_days >= 0) as median_publication_lag_days
    from a group by 1
)
select
    b.*,
    s.share_suppliers_with_id,
    s.median_publication_lag_days,
    -- mean of the components this buyer has data for; a buyer with no awards isn't marked down for supplier ids
    round(list_avg(list_filter([b.share_with_value, b.share_located, s.share_suppliers_with_id], lambda x: x is not null)), 3)
        as data_health_score
from per_buyer b
left join supp s using (buyer_name_norm)
where b.buyer_name_norm is not null
