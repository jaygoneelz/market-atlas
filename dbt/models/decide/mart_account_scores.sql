-- Market accounts ranked by the score of the awarded work they hold in the window
select
    o.company_number,
    a.name,
    a.itl1,
    a.in_crm,
    count(*) as awarded_opportunities,
    sum(o.value_gbp) as value_gbp,
    sum(o.market_potential_gbp) as market_potential_gbp,
    sum(o.score) as score,
    first(o.best_product_line order by o.score desc, o.best_product_line) as main_product_line,
    row_number() over (order by sum(o.score) desc, o.company_number) as rank
from {{ ref('fct_opportunity_scores') }} o
join {{ ref('dim_accounts') }} a using (company_number)
where o.kind = 'award'
group by o.company_number, a.name, a.itl1, a.in_crm
