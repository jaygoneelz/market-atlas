-- Where each opportunity's potential lands. A postcode puts it in one territory; with only a region it's split
-- evenly across that region's territories; with neither it stays unassigned.
with o as (select * from {{ ref('fct_opportunity_scores') }}),
areas as (select * from {{ ref('stg_crm_territory_areas') }}),
terr as (select * from {{ ref('stg_crm_territories') }}),
by_postcode as (
    select o.opp_key, a.territory_id, 1.0 as share, 'postcode' as basis
    from o join areas a on a.postcode_area = regexp_extract(o.location_postcode, '^([A-Z]+)', 1)
),
by_region as (
    select o.opp_key, t.territory_id, 1.0 / count(*) over (partition by o.opp_key) as share, 'region_split' as basis
    from o join terr t on t.itl1 = o.itl1
    where o.opp_key not in (select opp_key from by_postcode)
)
select * from by_postcode
union all
select * from by_region
