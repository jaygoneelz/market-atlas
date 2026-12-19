{% test shares_sum_to_one(model) %}
select opp_key, sum(share) as total from {{ model }} group by 1 having abs(sum(share) - 1) > 1e-9
{% endtest %}
