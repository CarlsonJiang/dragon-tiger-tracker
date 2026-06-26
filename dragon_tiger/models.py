from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class DragonTigerRecord:
    trade_date: date
    market: str
    stock_code: str
    stock_name: str
    reason: str
    seat_name: str
    buy_amount: float
    sell_amount: float

    @property
    def net_amount(self) -> float:
        return self.buy_amount - self.sell_amount


@dataclass(frozen=True)
class PriceBar:
    trade_date: date
    stock_code: str
    open_price: float
    high_price: float
    low_price: float
    close_price: float
    volume: float


@dataclass(frozen=True)
class SimulatedTrade:
    trade_date: date
    stock_code: str
    stock_name: str
    seat_name: str
    buy_rule: str
    buy_date: date
    buy_price: float
    sell_date: date
    sell_price: float
    holding_days: int
    return_pct: float
    failure_reason: str = ""


@dataclass(frozen=True)
class SeatProfile:
    seat_name: str
    trades: int
    win_rate: float
    average_return: float
    median_return: float
    max_drawdown: float
    total_net_buy: float
    active_days: int
    style_tag: str
    seat_type: str = "游资"


@dataclass(frozen=True)
class FollowSignal:
    trade_date: date
    stock_code: str
    stock_name: str
    score: float
    trigger_seats: tuple[str, ...]
    net_buy_amount: float
    suggested_rule: str
    risk_tags: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class PipelineResult:
    trade_date: date
    records_imported: int
    bars_imported: int
    profiles_generated: int
    signals_generated: int
    trades_simulated: int
    report_path: object


@dataclass(frozen=True)
class SeatLink:
    """两个席位的共现关系（同一股票同一交易日同时净买入）。"""
    seat_a: str
    seat_b: str
    co_occurrences: int
