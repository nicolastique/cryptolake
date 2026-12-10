-- Staging: rename, cast and standardize. No business logic here.
select
    snapshot_date,
    coin_id,
    upper(symbol)                        as symbol,
    name,
    current_price                        as price_usd,
    market_cap                           as market_cap_usd,
    market_cap_rank,
    total_volume                         as volume_24h_usd,
    high_24h                             as high_24h_usd,
    low_24h                              as low_24h_usd,
    price_change_percentage_24h          as price_change_pct_24h,
    circulating_supply,
    ath                                  as ath_usd,
    last_updated,
    ingested_at
from {{ source('raw', 'coin_markets') }}
where current_price is not null
