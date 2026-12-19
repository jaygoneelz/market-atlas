{% macro assumption(name) -%}
(select value from {{ ref('assumptions') }} where name = '{{ name }}')
{%- endmacro %}
