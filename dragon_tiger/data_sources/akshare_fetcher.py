from __future__ import annotations

import os
import time
from datetime import date
from typing import TYPE_CHECKING

from ..exceptions import DataSourceUnavailable
from ..models import DragonTigerRecord

if TYPE_CHECKING:
    from ..storage import TradingStore

_STOCK_LIST_REQUIRED_COLUMNS = ("代码", "名称", "上榜原因")
_SEAT_DETAIL_REQUIRED_COLUMNS = (
    "交易营业部名称",
    "买入金额",
    "卖出金额",
)
_last_call_time: float = 0.0


def fetch_dragon_tiger_records(
    trade_date: date,
    cache_store: "TradingStore | None" = None,
) -> list[DragonTigerRecord]:
    """通过 akshare 抓取指定交易日的龙虎榜席位明细。

    使用 akshare.stock_lhb_detail_em 获取上榜股票列表，
    再对每只股票调用 stock_lhb_stock_detail_em 获取席位买卖明细。
    akshare 无需 API key。抓取失败时抛 DataSourceUnavailable。
    非交易日或无龙虎榜数据时返回空列表。

    若提供 cache_store 且该日期已缓存，直接读库避免重复网络调用。
    """
    if cache_store is not None:
        cached = cache_store.list_dragon_tiger_records_by_date(trade_date)
        if cached:
            return cached

    import akshare as ak  # 延迟导入，避免包加载时强依赖网络

    date_str = trade_date.strftime("%Y%m%d")

    stock_list = _call_with_retry(
        lambda: ak.stock_lhb_detail_em(start_date=date_str, end_date=date_str),
        context=f"stock_lhb_detail_em({date_str})",
    )
    _validate_columns(stock_list, _STOCK_LIST_REQUIRED_COLUMNS, "stock_lhb_detail_em")

    if stock_list is None or stock_list.empty:
        return []

    records: list[DragonTigerRecord] = []
    for _, row in stock_list.iterrows():
        stock_code = str(row.get("代码", "")).strip()
        stock_name = str(row.get("名称", "")).strip()
        reason = str(row.get("上榜原因", "")).strip()
        if not stock_code:
            continue
        market = _infer_market(stock_code)

        for seat_name, buy_amount, sell_amount in _fetch_seat_details(
            ak, stock_code, date_str
        ):
            records.append(
                DragonTigerRecord(
                    trade_date=trade_date,
                    market=market,
                    stock_code=stock_code,
                    stock_name=stock_name,
                    reason=reason,
                    seat_name=seat_name,
                    buy_amount=buy_amount,
                    sell_amount=sell_amount,
                )
            )

    return records


def _fetch_seat_details(
    ak_module, stock_code: str, date_str: str
) -> list[tuple[str, float, float]]:
    """获取单只股票的席位明细，合并买入和卖出榜单并按(席位,买入,卖出)去重。"""
    seen: set[tuple[str, float, float]] = set()
    result: list[tuple[str, float, float]] = []

    for flag in ("买入", "卖出"):
        try:
            df = _call_with_retry(
                lambda: ak_module.stock_lhb_stock_detail_em(
                    symbol=stock_code, date=date_str, flag=flag
                ),
                context=f"stock_lhb_stock_detail_em({stock_code},{flag})",
                max_retries=1,
            )
        except DataSourceUnavailable:
            continue
        if df is None or df.empty:
            continue
        for _, seat_row in df.iterrows():
            seat_name = str(seat_row.get("交易营业部名称", "")).strip()
            buy_amount = float(seat_row.get("买入金额", 0) or 0)
            sell_amount = float(seat_row.get("卖出金额", 0) or 0)
            key = (seat_name, buy_amount, sell_amount)
            if key not in seen:
                seen.add(key)
                result.append((seat_name, buy_amount, sell_amount))

    return result


def _call_with_retry(func, context: str, max_retries: int = 3):
    """带限流间隔和指数退避重试的调用包装。"""
    _throttle()
    last_exc: Exception | None = None
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001 - akshare 底层异常类型不固定
            last_exc = exc
            if attempt < max_retries - 1:
                backoff = 0.5 * (2 ** attempt)
                time.sleep(backoff)
                _throttle()
    raise DataSourceUnavailable(f"akshare {context} failed after {max_retries} retries: {last_exc}") from last_exc


def _throttle() -> None:
    """按 DRAGON_TIGER_AKSHARE_INTERVAL（默认 0.3s）限制调用间隔。"""
    global _last_call_time
    interval = float(os.getenv("DRAGON_TIGER_AKSHARE_INTERVAL", "0.3"))
    elapsed = time.monotonic() - _last_call_time
    if elapsed < interval:
        time.sleep(interval - elapsed)
    _last_call_time = time.monotonic()


def _validate_columns(df, required: tuple[str, ...], source: str) -> None:
    if df is None or df.empty:
        return
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise DataSourceUnavailable(
            f"{source} 返回字段漂移，缺失列: {missing}；实际列: {list(df.columns)}"
        )


def _infer_market(stock_code: str) -> str:
    if stock_code.startswith("6"):
        return "SSE"
    if stock_code.startswith(("0", "3")):
        return "SZSE"
    if stock_code.startswith(("4", "8")):
        return "BSE"
    return "CN"
