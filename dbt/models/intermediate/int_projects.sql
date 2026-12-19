with p as (select * from {{ ref('stg_projects') }}),
lookup as (select * from read_csv('{{ var("lookup") }}')),
located as (
    select
        p.*,
        coalesce(
            p.delivery_itl1[1],
            case when p.delivery_postcode like 'BT%' then 'TLN' end,
            dl.itl1,
            case when p.buyer_postcode like 'BT%' then 'TLN' end,
            bl.itl1
        ) as itl1,
        case
            when len(p.delivery_itl1) > 0 then 'notice_region'
            when dl.itl1 is not null or p.delivery_postcode like 'BT%' then 'delivery_postcode'
            when bl.itl1 is not null or p.buyer_postcode like 'BT%' then 'buyer_postcode'
            else 'unknown'
        end as itl1_source,
        coalesce(p.awarded_value_gbp, p.tender_value_gbp) as value_gbp,
        case when coalesce(p.awarded_value_gbp, p.tender_value_gbp) is null then 'missing' else 'reported' end as value_status,
        regexp_replace(lower(p.title), '[^a-z0-9]+', '', 'g') as title_key
    from p
    left join lookup dl on dl.district = split_part(p.delivery_postcode, ' ', 1)
    left join lookup bl on bl.district = split_part(p.buyer_postcode, ' ', 1)
),
fts as (select ocid, buyer_name_norm, title_key from located where source = 'fts')
-- the same procurement is sometimes published on both services; keep the Find a Tender copy as primary
select
    l.*,
    f.ocid as duplicate_of
from located l
left join fts f
    on l.source = 'cf' and f.buyer_name_norm = l.buyer_name_norm and f.title_key = l.title_key and length(l.title_key) > 12
qualify row_number() over (partition by l.ocid order by f.ocid) = 1
