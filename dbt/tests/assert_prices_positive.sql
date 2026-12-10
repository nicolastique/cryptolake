-- Singular test: fails if any row is returned. Prices must be strictly positive.
select *
from {{ ref('fct_coin_daily') }}
where price_usd <= 0
