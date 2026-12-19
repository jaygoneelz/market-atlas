-- synthetic headcount against real-data market potential
with pot as (
    select ot.territory_id, sum(o.market_potential_gbp * ot.share) as market_potential_gbp,
           sum(o.score * ot.share) as score, sum(ot.share) as opportunities
    from {{ ref('mart_opportunity_territory') }} ot
    join {{ ref('fct_opportunity_scores') }} o using (opp_key)
    group by 1
)
select
    t.territory_id,
    t.itl1,
    t.rep_count,
    coalesce(p.market_potential_gbp, 0) as market_potential_gbp,
    coalesce(p.score, 0) as score,
    coalesce(p.opportunities, 0) as opportunities,
    coalesce(p.market_potential_gbp, 0) / t.rep_count as potential_per_rep_gbp
from {{ ref('stg_crm_territories') }} t
left join pot p using (territory_id)
