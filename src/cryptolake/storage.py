"""Data lake access (any S3-compatible store, e.g. SeaweedFS) for raw JSON snapshots."""

from __future__ import annotations

import json
import os
from typing import Any

RAW_PREFIX = "coingecko/markets"


def raw_key(snapshot_date: str) -> str:
    """Hive-style partitioned key, e.g. coingecko/markets/dt=2026-12-10/markets.json."""
    return f"{RAW_PREFIX}/dt={snapshot_date}/markets.json"


def get_client() -> Any:
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=os.environ.get("S3_ENDPOINT", "http://localhost:8333"),
        aws_access_key_id=os.environ.get("S3_ACCESS_KEY", "cryptolake"),
        aws_secret_access_key=os.environ.get("S3_SECRET_KEY", "cryptolake"),
        region_name="us-east-1",
        config=Config(s3={"addressing_style": "path"}),
    )


def ensure_bucket(client: Any, bucket: str) -> None:
    existing = {b["Name"] for b in client.list_buckets().get("Buckets", [])}
    if bucket not in existing:
        client.create_bucket(Bucket=bucket)


def put_json(bucket: str, key: str, payload: Any, client: Any = None) -> None:
    client = client or get_client()
    ensure_bucket(client, bucket)
    client.put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(payload).encode("utf-8"),
        ContentType="application/json",
    )


def get_json(bucket: str, key: str, client: Any = None) -> Any:
    client = client or get_client()
    obj = client.get_object(Bucket=bucket, Key=key)
    return json.loads(obj["Body"].read())
