-- synthetic: CRM of the fictional supplier, joined to its match result
select
    a.crm_account_id,
    a.account_name,
    a.postcode,
    a.owner_rep_id,
    a.created_date,
    a.relationship,
    m.company_number,
    m.confidence,
    m.band,
    m.ambiguous
from read_parquet('{{ var("work") }}/crm/crm_accounts.parquet') a
left join read_parquet('{{ var("work") }}/crm_matches/*.parquet') m using (crm_account_id)
