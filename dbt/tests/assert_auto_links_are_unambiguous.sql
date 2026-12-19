select supplier_key from {{ ref('fct_awards') }} where band = 'auto' and ambiguous and match_method <> 'companies_house_id'
