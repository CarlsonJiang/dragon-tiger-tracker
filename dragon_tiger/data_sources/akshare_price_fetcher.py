from __future__ import annotations

from datetime import date

from ..exceptions import DataSourceUnavailable
from ..models import PriceBar
from .akshare_fetcher import _call_with_retry, _validate_columns

_REQUIRED_COLUMNS = ("日期", "开盘", "收盘", "最高", "最低", "成交量")


def fetch_price_bars(
    stock_code: str,
    start_date: date,
    end_date: date,
    adjust: str = "qfq",
) -> list[PriceBar]:
    """通过 akshare.stock_zh_a_hist 抓取指定股票指定区间的日 K 线。

    akshare 无需 API key。抓取失败抛 DataSourceUnavailable。
    adjust 默认 qfq（前复权），与模拟跟单语义一致。
    """
    import akshare as ak

    start_str = start_date.strftime("%Y%m%d")
    end_str = end_date.strftime("%Y%m%d")

    df = _call_with_retry(
        lambda: ak.stock_zh_a_hist(
            symbol=stock_code,
            period="daily",
            start_date=start_str,
            end_date=end_str,
            adjust=adjust,
        ),
        context=f"stock_zh_a_hist({stock_code},{start_str},{end_str})",
    )
    _validate_columns(df, _REQUIRED_COLUMNS, "stock_zh_a_hist")

    if df is None or df.empty:
        return []

    bars: list[PriceBar] = []
    for _, row in df.iterrows():
        bars.append(
            PriceBar(
                trade_date=date.fromisoformat(str(row["日期"]).strip()),
                stock_code=stock_code,
                open_price=float(row["开盘"]),
                high_price=float(row["最高"]),
                low_price=float(row["最低"]),
                close_price=float(row["收盘"]),
                volume=float(row["成交量"]),
            )
        )
    bars.sort(key=lambda bar: bar.trade_date)
    return bars
