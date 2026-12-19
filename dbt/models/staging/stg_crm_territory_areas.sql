-- synthetic
select * from read_parquet('{{ var("work") }}/crm/territory_areas.parquet')
