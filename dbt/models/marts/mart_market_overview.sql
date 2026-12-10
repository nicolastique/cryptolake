-- Mart: market-wide daily overview over the tracked top-N coins.
select
    snapshot_date,
    count(*)                                                        as coins_tracked,
    sum(market_cap_usd)                                             as total_market_cap_usd,
    sum(volume_24h_usd)                                             as total_volume_24h_usd,
    sum(market_cap_usd) filter (where coin_id = 'bitcoin')
        / nullif(sum(market_cap_usd), 0)                            as btc_dominance
from {{ ref('fct_coin_daily') }}
group by snapshot_date
