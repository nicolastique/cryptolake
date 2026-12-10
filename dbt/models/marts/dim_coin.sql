-- Dimension: one row per coin with its latest descriptive attributes.
with ranked as (
    select
        coin_id,
        symbol,
        name,
        snapshot_date,
        min(snapshot_date) over (partition by coin_id) as first_seen_date,
        row_number() over (partition by coin_id order by snapshot_date desc) as rn
    from {{ ref('stg_coin_markets') }}
)

select
    coin_id,
    symbol,
    name,
    first_seen_date,
    snapshot_date as last_seen_date
from ranked
where rn = 1
