select * from read_parquet('{{ var("work") }}/supplier_match_eval/*.parquet')
