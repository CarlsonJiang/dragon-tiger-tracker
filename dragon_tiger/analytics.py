from __future__ import annotations

from collections import defaultdict
from datetime import date
from statistics import median

from .models import DragonTigerRecord, FollowSignal, PriceBar, SeatLink, SeatProfile, SimulatedTrade


def simulate_follow_trades(
    records: list[DragonTigerRecord],
    bars: list[PriceBar],
    holding_days: tuple[int, ...] = (1, 3, 5, 10),
    buy_rule: str = "next_open",
) -> list[SimulatedTrade]:
    if buy_rule != "next_open":
        raise ValueError(f"Unsupported buy rule: {buy_rule}")

    bars_by_code = _bars_by_code(bars)
    trades: list[SimulatedTrade] = []

    for record in records:
        if record.net_amount <= 0:
            continue

        stock_bars = bars_by_code.get(record.stock_code, [])
        entry_index = _first_bar_after(stock_bars, record.trade_date)
        if entry_index is None:
            continue

        entry_bar = stock_bars[entry_index]
        for days in holding_days:
            exit_index = entry_index + days - 1
            if exit_index >= len(stock_bars):
                continue
            exit_bar = stock_bars[exit_index]
            if entry_bar.open_price <= 0:
                continue

            trades.append(
                SimulatedTrade(
                    trade_date=record.trade_date,
                    stock_code=record.stock_code,
                    stock_name=record.stock_name,
                    seat_name=record.seat_name,
                    buy_rule=buy_rule,
                    buy_date=entry_bar.trade_date,
                    buy_price=entry_bar.open_price,
                    sell_date=exit_bar.trade_date,
                    sell_price=exit_bar.close_price,
                    holding_days=days,
                    return_pct=(exit_bar.close_price - entry_bar.open_price)
                    / entry_bar.open_price,
                )
            )

    return trades


def build_seat_profiles(
    records: list[DragonTigerRecord],
    bars: list[PriceBar],
    holding_days: tuple[int, ...] = (1,),
) -> dict[str, SeatProfile]:
    trades = simulate_follow_trades(records, bars, holding_days=holding_days)
    trades_by_seat: dict[str, list[SimulatedTrade]] = defaultdict(list)
    net_by_seat: dict[str, float] = defaultdict(float)
    days_by_seat: dict[str, set[date]] = defaultdict(set)

    for record in records:
        if record.net_amount <= 0:
            continue
        net_by_seat[record.seat_name] += record.net_amount
        days_by_seat[record.seat_name].add(record.trade_date)

    for trade in trades:
        trades_by_seat[trade.seat_name].append(trade)

    profiles: dict[str, SeatProfile] = {}
    for seat_name in sorted(net_by_seat):
        seat_trades = trades_by_seat.get(seat_name, [])
        returns = [trade.return_pct for trade in seat_trades]
        wins = [value for value in returns if value > 0]
        average_return = sum(returns) / len(returns) if returns else 0.0
        median_return = median(returns) if returns else 0.0
        max_drawdown = min(returns) if returns else 0.0
        win_rate = len(wins) / len(returns) if returns else 0.0
        profiles[seat_name] = SeatProfile(
            seat_name=seat_name,
            trades=len(returns),
            win_rate=win_rate,
            average_return=average_return,
            median_return=median_return,
            max_drawdown=max_drawdown,
            total_net_buy=net_by_seat[seat_name],
            active_days=len(days_by_seat[seat_name]),
            style_tag=_style_tag(average_return, win_rate, len(returns)),
            seat_type=classify_seat(seat_name),
        )

    return profiles


def classify_seat(seat_name: str) -> str:
    """按席位名称关键词分类：机构专用→机构；沪深股通→北向；其余→游资。"""
    if "机构" in seat_name:
        return "机构"
    if "沪股通" in seat_name or "深股通" in seat_name or "股通" in seat_name:
        return "北向"
    return "游资"


def build_seat_network(records: list[DragonTigerRecord]) -> list[SeatLink]:
    """统计席位两两共现：同一股票同一交易日同时净买入的席位对。

    返回按共现次数降序排列的 SeatLink 列表（仅共现 >= 2 次的对）。
    """
    pairs: dict[tuple[str, str], int] = defaultdict(int)
    groups: dict[tuple[date, str], set[str]] = defaultdict(set)
    for record in records:
        if record.net_amount > 0:
            groups[(record.trade_date, record.stock_code)].add(record.seat_name)

    for seats in groups.values():
        ordered = sorted(seats)
        for i in range(len(ordered)):
            for j in range(i + 1, len(ordered)):
                pairs[(ordered[i], ordered[j])] += 1

    links = [
        SeatLink(seat_a=a, seat_b=b, co_occurrences=count)
        for (a, b), count in pairs.items()
        if count >= 2
    ]
    links.sort(key=lambda link: link.co_occurrences, reverse=True)
    return links


def score_follow_signals(
    records: list[DragonTigerRecord],
    profiles: dict[str, SeatProfile],
) -> list[FollowSignal]:
    groups: dict[tuple[date, str, str], list[DragonTigerRecord]] = defaultdict(list)
    for record in records:
        if record.net_amount > 0:
            groups[(record.trade_date, record.stock_code, record.stock_name)].append(record)

    signals: list[FollowSignal] = []
    for (trade_date, stock_code, stock_name), stock_records in groups.items():
        trigger_seats = tuple(sorted({record.seat_name for record in stock_records}))
        net_buy = sum(record.net_amount for record in stock_records)
        profile_values = [profiles.get(record.seat_name) for record in stock_records]
        profile_values = [profile for profile in profile_values if profile is not None]
        avg_win_rate = _average([profile.win_rate for profile in profile_values])
        avg_return = _average([profile.average_return for profile in profile_values])
        worst_drawdown = min([profile.max_drawdown for profile in profile_values], default=0.0)
        confluence_bonus = 15.0 if len(trigger_seats) >= 2 else 0.0
        liquidity_proxy = min(net_buy / 10_000_000, 10.0)
        score = (
            40.0 * avg_win_rate
            + 120.0 * avg_return
            + 2.0 * liquidity_proxy
            + confluence_bonus
        )

        tags: list[str] = []
        if len(trigger_seats) >= 2:
            tags.append("多个强席位共振")
        if worst_drawdown <= -0.08:
            tags.append("席位近期回撤较大")
        if net_buy < 3_000_000:
            tags.append("净买入强度偏低")

        signals.append(
            FollowSignal(
                trade_date=trade_date,
                stock_code=stock_code,
                stock_name=stock_name,
                score=round(score, 4),
                trigger_seats=trigger_seats,
                net_buy_amount=net_buy,
                suggested_rule="next_open",
                risk_tags=tuple(tags),
            )
        )

    return sorted(signals, key=lambda signal: signal.score, reverse=True)


def _bars_by_code(bars: list[PriceBar]) -> dict[str, list[PriceBar]]:
    grouped: dict[str, list[PriceBar]] = defaultdict(list)
    for bar in bars:
        grouped[bar.stock_code].append(bar)
    for stock_bars in grouped.values():
        stock_bars.sort(key=lambda bar: bar.trade_date)
    return dict(grouped)


def _first_bar_after(bars: list[PriceBar], trade_date: date) -> int | None:
    for index, bar in enumerate(bars):
        if bar.trade_date > trade_date:
            return index
    return None


def _average(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _style_tag(average_return: float, win_rate: float, trades: int) -> str:
    if trades == 0:
        return "样本不足"
    if win_rate >= 0.6 and average_return > 0:
        return "强势延续"
    if win_rate < 0.4 or average_return < 0:
        return "近期失效"
    return "中性观察"
