-- Fact: one row per coin per day, with the daily return vs. the previous snapshot.
with base as (
    select * from {{ ref('stg_coin_markets') }}
),

with_prev as (
    select
        *,
        lag(price_usd) over (partition by coin_id order by snapshot_date) as prev_price_usd
    from base
)

select
    md5(coin_id || '-' || snapshot_date::text) as coin_day_key,
    snapshot_date,
    coin_id,
    price_usd,
    market_cap_usd,
    volume_24h_usd,
    market_cap_rank,
    prev_price_usd,
    case
        when prev_price_usd is null or prev_price_usd = 0 then null
        else price_usd / prev_price_usd - 1
    end as daily_return
from with_prev
