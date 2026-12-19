-- synthetic
select * from read_parquet('{{ var("work") }}/crm/contacts.parquet')
