-- synthetic
select * from read_parquet('{{ var("work") }}/crm/territories.parquet')
