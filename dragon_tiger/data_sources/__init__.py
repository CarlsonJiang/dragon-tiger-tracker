from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from ..exceptions import DataSourceUnavailable
from ..models import DragonTigerRecord
from .akshare_fetcher import fetch_dragon_tiger_records
from .csv_loader import load_dragon_tiger_csv, load_price_bars_csv

if TYPE_CHECKING:
    from ..storage import TradingStore

__all__ = [
    "fetch_dragon_tiger_records",
    "load_dragon_tiger",
    "load_dragon_tiger_csv",
    "load_price_bars_csv",
]


def load_dragon_tiger(
    trade_date: date,
    csv_fallback: str | Path | None = None,
    cache_store: "TradingStore | None" = None,
) -> list[DragonTigerRecord]:
    """优先 akshare 抓取当日龙虎榜（命中 cache_store 则直接读库），失败时回退 CSV。"""
    try:
        records = fetch_dragon_tiger_records(trade_date, cache_store=cache_store)
    except DataSourceUnavailable:
        if csv_fallback is None:
            raise
        return load_dragon_tiger_csv(csv_fallback)
    return records
