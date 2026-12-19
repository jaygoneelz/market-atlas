-- the must-win list must reach the target share of total score, and dropping its last item must fall short
with t as (select sum(score) as total from {{ ref('fct_opportunity_scores') }}),
m as (select sum(score) as kept, min(score) as smallest from {{ ref('mart_must_win') }})
select * from m, t
where m.kept / t.total < {{ assumption('must_win_share') }}
   or (m.kept - m.smallest) / t.total >= {{ assumption('must_win_share') }}
