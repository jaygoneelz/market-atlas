-- How well a project fits the fictional supplier's product lines, from its CPV codes and from its text.
-- For each code only the most specific matching prefix counts, so "45261000 roof coverings" isn't diluted by "452".
with p as (
    select ocid, cpv_codes, cpv_main,
           -- a project can list services codes first; materials share comes from its first construction code
           coalesce(list_filter(cpv_codes, lambda c: starts_with(c, '45'))[1], '45000000') as cpv_construction,
           lower(coalesce(title, '') || ' ' || coalesce(description, '')) as txt
    from {{ ref('int_projects') }}
    where duplicate_of is null
),
codes as (select ocid, unnest(cpv_codes) as cpv from p),
cpv_match as (
    select c.ocid, c.cpv, r.product_line, r.weight, length(r.cpv_prefix) as plen,
           max(length(r.cpv_prefix)) over (partition by c.ocid, c.cpv) as best_len
    from codes c
    join {{ ref('cpv_product_relevance') }} r on starts_with(c.cpv, r.cpv_prefix)
),
cpv_lines as (
    select ocid, product_line, max(weight) as w from cpv_match where plen = best_len group by 1, 2
),
text_lines as (
    select p.ocid, k.product_line, max(k.weight) as w
    from p join {{ ref('text_keywords') }} k on regexp_matches(p.txt, k.pattern)
    group by 1, 2
),
lines as (
    select coalesce(c.ocid, t.ocid) as ocid, coalesce(c.product_line, t.product_line) as product_line,
           c.w as cpv_w, t.w as text_w, greatest(coalesce(c.w, 0), coalesce(t.w, 0)) as w
    from cpv_lines c full outer join text_lines t using (ocid, product_line)
),
ranked as (select *, max(w) over (partition by ocid) as top_w from lines),
per_project as (
    select ocid,
           max(cpv_w) as cpv_relevance,
           max(text_w) as text_relevance,
           max(w) as relevance,
           -- a tie at the top is settled by the notice text; if the text doesn't settle it, no single line is named
           case
               when count(*) filter (where w = top_w) = 1 then first(product_line) filter (where w = top_w)
               when count(*) filter (where w = top_w and text_w = top_w) = 1 then first(product_line) filter (where w = top_w and text_w = top_w)
               else 'several'
           end as best_product_line,
           list(distinct product_line order by product_line) filter (where cpv_w >= 0.5) as cpv_lines,
           list(distinct product_line order by product_line) filter (where text_w is not null) as text_lines
    from ranked group by 1
),
materials as (
    select p.ocid, s.materials_share, s.label as cpv_group,
           row_number() over (partition by p.ocid order by length(s.cpv_prefix) desc) as rk
    from p join {{ ref('cpv_materials_share') }} s on starts_with(p.cpv_construction, s.cpv_prefix)
)
select
    p.ocid,
    p.cpv_main,
    p.cpv_construction,
    m.cpv_group,
    m.materials_share,
    coalesce(pp.cpv_relevance, 0) as cpv_relevance,
    coalesce(pp.text_relevance, 0) as text_relevance,
    coalesce(pp.relevance, 0) as relevance,
    pp.best_product_line,
    p.cpv_construction in ('45000000', '45200000', '45210000', '45300000', '45400000', '45450000', '45453000') as generic_cpv,
    -- the text names product lines the specific CPV codes don't cover: one of the documented CPV reliability problems
    (len(coalesce(pp.cpv_lines, [])) > 0 and len(coalesce(pp.text_lines, [])) > 0
        and len(list_intersect(pp.cpv_lines, pp.text_lines)) = 0) as cpv_text_mismatch
from p
left join per_project pp using (ocid)
left join materials m on m.ocid = p.ocid and m.rk = 1
