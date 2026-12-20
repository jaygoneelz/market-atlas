-- synthetic reps: each rep's top items for the week. An account's CRM owner gets it; otherwise it goes round-robin
-- to the reps of the territory holding the largest share of its potential, best items first.
with o as (select * from {{ ref('fct_opportunity_scores') }}),
mw as (select opp_key from {{ ref('mart_must_win') }}),
home as (
    select opp_key, first(territory_id order by share desc, territory_id) as territory_id from {{ ref('mart_opportunity_territory') }} group by 1
),
reps as (
    select rep_id, territory_id, row_number() over (partition by territory_id order by rep_id) - 1 as slot,
           count(*) over (partition by territory_id) as n
    from {{ ref('stg_crm_reps') }}
),
unowned as (
    select o.opp_key, h.territory_id,
           row_number() over (partition by h.territory_id order by o.score desc, o.opp_key) - 1 as seq
    from o join home h using (opp_key)
    where o.owner_rep_id is null
),
assigned as (
    select o.opp_key, o.owner_rep_id as rep_id, 'account owner' as why from o where o.owner_rep_id is not null
    union all
    select u.opp_key, r.rep_id, 'territory rotation' from unowned u join reps r on r.territory_id = u.territory_id and r.slot = u.seq % r.n
),
items as (
    select a.rep_id, a.why, o.*, o.opp_key in (select opp_key from mw) as must_win,
           row_number() over (partition by a.rep_id order by (o.opp_key in (select opp_key from mw)) desc, o.score desc, o.opp_key) as priority
    from assigned a join o using (opp_key)
)
select
    rep_id, priority, must_win, why, opp_key, kind, ocid, company_number, title, buyer_name, best_product_line,
    value_gbp, value_status, p_win, relevance, score, notice_url,
    case
        when kind = 'award' and in_crm then 'Contact the account about this awarded project'
        when kind = 'award' then 'Create the account in the CRM and contact them about this awarded project'
        else 'Brief: identify likely bidders before the deadline'
    end as action
from items
where priority <= 10
