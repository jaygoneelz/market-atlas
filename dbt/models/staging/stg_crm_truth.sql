-- synthetic: generator's answer key, used only to measure matching
select * from read_parquet('{{ var("work") }}/crm/_truth_accounts.parquet')
