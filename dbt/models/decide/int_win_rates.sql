-- synthetic: smoothed historical win rate per relationship tier, from the fictional CRM's closed opportunities
with closed as (
    select a.relationship, o.stage = 'won' as won
    from {{ ref('stg_crm_opportunities') }} o
    join {{ ref('stg_crm_accounts') }} a using (crm_account_id)
    where o.stage in ('won', 'lost')
),
tiers as (
    select relationship as tier, count(*) filter (where won) as wins, count(*) as closed from closed group by 1
    union all
    select 'all', count(*) filter (where won), count(*) from closed
)
select
    tier, wins, closed,
    (wins + {{ assumption('win_prior_wins') }}) / (closed + {{ assumption('win_prior_wins') }} + {{ assumption('win_prior_losses') }}) as win_rate
from tiers
