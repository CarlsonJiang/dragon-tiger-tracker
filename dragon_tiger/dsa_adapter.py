"""DSA 适配层：daily_stock_analysis 调用龙虎榜能力的唯一入口。

模仿 alphasift.dsa_adapter 模式，提供：
- is_enabled: 检查 DRAGON_TIGER_ENABLED 开关
- get_dragon_tiger_context: 获取指定股票的龙虎榜上下文
- build_dragon_tiger_block: 构建 AnalysisContextPack 的 dragon_tiger block
- run_daily_pipeline: 执行龙虎榜日 pipeline（供 DSA 调度器每日调用）
"""

from __future__ import annotations

import os
from dataclasses import asdict
from datetime import date
from pathlib import Path

from .analytics import build_seat_network, build_seat_profiles, score_follow_signals, simulate_follow_trades
from .data_sources import load_dragon_tiger
from .data_sources.akshare_price_fetcher import fetch_price_bars
from .exceptions import DataSourceUnavailable
from .logging import get_logger
from .models import PriceBar
from .storage import TradingStore

_DEFAULT_DB_PATH = "data/dragon_tiger.db"
_BLOCK_SOURCE = "dragon_tiger"
_AUTO_BAR_LOOKBACK_DAYS = 45
_logger = get_logger()


def is_enabled() -> bool:
    """检查 DRAGON_TIGER_ENABLED 环境变量是否开启。"""
    return os.getenv("DRAGON_TIGER_ENABLED", "false").lower() in ("1", "true", "yes")


def get_dragon_tiger_context(stock_code: str, trade_date: date) -> dict | None:
    """返回指定股票在指定日期的龙虎榜上下文，供 DSA AnalysisContextPack 注入。

    先从 SQLite 查；查不到则按需抓取。返回 None 表示无数据且无法获取。
    """
    store = _get_store()
    store.init_schema()
    records = store.list_dragon_tiger_records_by_stock(stock_code, trade_date)
    if not records:
        try:
            all_records = load_dragon_tiger(trade_date, cache_store=store)
        except DataSourceUnavailable as exc:
            _logger.warning("dragon_tiger context fetch failed stock=%s date=%s err=%s", stock_code, trade_date, exc)
            return None
        if not all_records:
            return None
        store.upsert_dragon_tiger_records(all_records)
        records = [
            record
            for record in all_records
            if record.stock_code == stock_code and record.trade_date == trade_date
        ]
        if not records:
            return None

    seat_names = sorted({record.seat_name for record in records})
    seat_profiles = store.list_seat_profiles_by_names(seat_names)
    signals = store.list_follow_signals_by_stock(stock_code, trade_date)
    simulated_trades = store.list_simulated_trades_by_stock(stock_code)

    _logger.info(
        "dragon_tiger context built stock=%s date=%s records=%d profiles=%d signal=%s",
        stock_code, trade_date, len(records), len(seat_profiles), bool(signals),
    )
    return {
        "status": "available",
        "records": [asdict(record) for record in records],
        "seat_profiles": [asdict(profile) for profile in seat_profiles],
        "follow_signal": asdict(signals[0]) if signals else None,
        "simulated_trades": [asdict(trade) for trade in simulated_trades],
        "seat_network": [asdict(link) for link in build_seat_network(records)],
    }


def build_dragon_tiger_block(stock_code: str, trade_date: date) -> dict:
    """构建 AnalysisContextPack 的 dragon_tiger block，遵循 DSA block schema。"""
    context = get_dragon_tiger_context(stock_code, trade_date)
    if context is None:
        return {
            "status": "no_data",
            "source": _BLOCK_SOURCE,
            "data": {},
        }
    return {
        "status": context["status"],
        "source": _BLOCK_SOURCE,
        "data": {
            "records": context["records"],
            "seat_profiles": context["seat_profiles"],
            "follow_signal": context["follow_signal"],
            "simulated_trades": context["simulated_trades"],
            "seat_network": context["seat_network"],
        },
    }


def run_daily_pipeline(
    trade_date: date, bars: list[PriceBar] | None = None
) -> dict:
    """执行龙虎榜日 pipeline（抓取→入库→画像→评分→模拟）。

    供 DSA 调度器在每日分析前调用。bars 可由 DSA 传入行情数据；
    为 None 时从龙虎榜自身 DB 查询。返回执行摘要供审计。
    """
    store = _get_store()
    store.init_schema()
    _logger.info("dragon_tiger pipeline start date=%s", trade_date)

    daily_records = load_dragon_tiger(trade_date, cache_store=store)
    store.upsert_dragon_tiger_records(daily_records)
    _logger.info("dragon_tiger pipeline records_imported=%d", len(daily_records))

    if bars is None:
        bars = _auto_fetch_bars(daily_records, store)
    else:
        store.upsert_price_bars(bars)
    _logger.info("dragon_tiger pipeline bars_used=%d", len(bars))

    all_records = store.list_dragon_tiger_records()
    all_bars = store.list_price_bars() if not bars else bars

    profiles = build_seat_profiles(all_records, all_bars)
    store.upsert_seat_profiles(profiles)
    _logger.info("dragon_tiger pipeline profiles_generated=%d", len(profiles))

    daily_stock_records = [
        record for record in all_records if record.trade_date == trade_date
    ]
    signals = score_follow_signals(daily_stock_records, profiles)
    store.upsert_follow_signals(signals)
    _logger.info("dragon_tiger pipeline signals_generated=%d", len(signals))

    trades = simulate_follow_trades(daily_stock_records, all_bars)
    store.upsert_simulated_trades(trades)
    _logger.info("dragon_tiger pipeline trades_simulated=%d", len(trades))

    summary = {
        "trade_date": trade_date.isoformat(),
        "records_imported": len(daily_records),
        "profiles_generated": len(profiles),
        "signals_generated": len(signals),
        "trades_simulated": len(trades),
    }
    _logger.info("dragon_tiger pipeline done summary=%s", summary)
    return summary


def _get_store() -> TradingStore:
    db_path = os.getenv("DRAGON_TIGER_DB_PATH", _DEFAULT_DB_PATH)
    return TradingStore(Path(db_path))


def _auto_fetch_bars(daily_records, store: TradingStore) -> list[PriceBar]:
    """为当日上榜股票自动抓取近 _AUTO_BAR_LOOKBACK_DAYS 天行情，供模拟跟单使用。

    单只股票抓取失败不中断整体流程（该股无模拟跟单结果）。
    """
    from datetime import timedelta

    if not daily_records:
        return []
    stock_codes = sorted({record.stock_code for record in daily_records})
    trade_date = daily_records[0].trade_date
    start = trade_date - timedelta(days=_AUTO_BAR_LOOKBACK_DAYS)
    end = max(trade_date, date.today())

    all_bars: list[PriceBar] = []
    for code in stock_codes:
        try:
            bars = fetch_price_bars(code, start, end)
        except DataSourceUnavailable:
            continue
        all_bars.extend(bars)
    if all_bars:
        store.upsert_price_bars(all_bars)
    return all_bars
