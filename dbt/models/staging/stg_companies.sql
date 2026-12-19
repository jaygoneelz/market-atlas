select
    c.company_number,
    c.name,
    c.postcode,
    c.status,
    c.incorporated,
    c.sic_1,
    c.sic_2,
    l.itl1
from read_parquet('{{ var("companies") }}') c
left join read_csv('{{ var("lookup") }}') l on l.district = split_part(c.postcode, ' ', 1)
