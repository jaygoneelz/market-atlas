-- synthetic
select * from read_parquet('{{ var("work") }}/crm/opportunities.parquet')
