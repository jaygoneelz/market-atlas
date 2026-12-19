with ranked as (
    select *,
           row_number() over (order by score desc, opp_key) as rank,
           sum(score) over (order by score desc, opp_key rows between unbounded preceding and 1 preceding) as score_before,
           sum(score) over () as score_total
    from {{ ref('fct_opportunity_scores') }}
)
select *, coalesce(score_before, 0) / score_total as cumulative_share_before
from ranked
where coalesce(score_before, 0) / score_total < {{ assumption('must_win_share') }}
