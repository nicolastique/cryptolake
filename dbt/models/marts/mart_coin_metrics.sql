-- Mart: analytics-ready metrics per coin per day (7-day moving average,
-- 7-day volatility, and rank movement). Built for dashboards.
-- rank_change > 0 means the coin climbed the market-cap ranking.
select
    f.snapshot_date,
    f.coin_id,
    d.symbol,
    d.name,
    f.price_usd,
    f.market_cap_usd,
    f.volume_24h_usd,
    f.market_cap_rank,
    f.daily_return,
    avg(f.price_usd) over w7                  as price_ma_7d,
    stddev_samp(f.daily_return) over w7       as volatility_7d,
    lag(f.market_cap_rank) over (partition by f.coin_id order by f.snapshot_date)
        - f.market_cap_rank                   as rank_change
from {{ ref('fct_coin_daily') }} as f
inner join {{ ref('dim_coin') }} as d on f.coin_id = d.coin_id
window w7 as (
    partition by f.coin_id
    order by f.snapshot_date
    rows between 6 preceding and current row
)
