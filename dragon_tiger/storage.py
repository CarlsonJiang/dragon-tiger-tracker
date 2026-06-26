from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from typing import Iterator

from .models import DragonTigerRecord, FollowSignal, PriceBar, SeatProfile, SimulatedTrade


class TradingStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    def init_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS dragon_tiger_records (
                    trade_date TEXT NOT NULL,
                    market TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    seat_name TEXT NOT NULL,
                    buy_amount REAL NOT NULL,
                    sell_amount REAL NOT NULL,
                    net_amount REAL NOT NULL,
                    PRIMARY KEY (trade_date, market, stock_code, reason, seat_name)
                );

                CREATE TABLE IF NOT EXISTS price_bars (
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    open_price REAL NOT NULL,
                    high_price REAL NOT NULL,
                    low_price REAL NOT NULL,
                    close_price REAL NOT NULL,
                    volume REAL NOT NULL,
                    PRIMARY KEY (trade_date, stock_code)
                );

                CREATE TABLE IF NOT EXISTS seat_profiles (
                    seat_name TEXT PRIMARY KEY,
                    trades INTEGER NOT NULL,
                    win_rate REAL NOT NULL,
                    average_return REAL NOT NULL,
                    median_return REAL NOT NULL,
                    max_drawdown REAL NOT NULL,
                    total_net_buy REAL NOT NULL,
                    active_days INTEGER NOT NULL,
                    style_tag TEXT NOT NULL,
                    seat_type TEXT NOT NULL DEFAULT '游资'
                );

                CREATE TABLE IF NOT EXISTS follow_signals (
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT NOT NULL,
                    score REAL NOT NULL,
                    trigger_seats_json TEXT NOT NULL,
                    net_buy_amount REAL NOT NULL,
                    suggested_rule TEXT NOT NULL,
                    risk_tags_json TEXT NOT NULL,
                    PRIMARY KEY (trade_date, stock_code)
                );

                CREATE TABLE IF NOT EXISTS simulated_trades (
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT NOT NULL,
                    seat_name TEXT NOT NULL,
                    buy_rule TEXT NOT NULL,
                    buy_date TEXT NOT NULL,
                    buy_price REAL NOT NULL,
                    sell_date TEXT NOT NULL,
                    sell_price REAL NOT NULL,
                    holding_days INTEGER NOT NULL,
                    return_pct REAL NOT NULL,
                    failure_reason TEXT NOT NULL,
                    PRIMARY KEY (
                        trade_date, stock_code, seat_name, buy_rule, buy_date, holding_days
                    )
                );
                """
            )
            # 迁移：为旧库补 seat_type 列（已存在则忽略）
            try:
                conn.execute("ALTER TABLE seat_profiles ADD COLUMN seat_type TEXT NOT NULL DEFAULT '游资'")
            except sqlite3.OperationalError:
                pass

    def upsert_dragon_tiger_records(self, records: list[DragonTigerRecord]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO dragon_tiger_records (
                    trade_date, market, stock_code, stock_name, reason, seat_name,
                    buy_amount, sell_amount, net_amount
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trade_date, market, stock_code, reason, seat_name)
                DO UPDATE SET
                    stock_name = excluded.stock_name,
                    buy_amount = excluded.buy_amount,
                    sell_amount = excluded.sell_amount,
                    net_amount = excluded.net_amount
                """,
                [
                    (
                        record.trade_date.isoformat(),
                        record.market,
                        record.stock_code,
                        record.stock_name,
                        record.reason,
                        record.seat_name,
                        record.buy_amount,
                        record.sell_amount,
                        record.net_amount,
                    )
                    for record in records
                ],
            )

    def upsert_price_bars(self, bars: list[PriceBar]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO price_bars (
                    trade_date, stock_code, open_price, high_price, low_price,
                    close_price, volume
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trade_date, stock_code)
                DO UPDATE SET
                    open_price = excluded.open_price,
                    high_price = excluded.high_price,
                    low_price = excluded.low_price,
                    close_price = excluded.close_price,
                    volume = excluded.volume
                """,
                [
                    (
                        bar.trade_date.isoformat(),
                        bar.stock_code,
                        bar.open_price,
                        bar.high_price,
                        bar.low_price,
                        bar.close_price,
                        bar.volume,
                    )
                    for bar in bars
                ],
            )

    def upsert_seat_profiles(self, profiles: dict[str, SeatProfile]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO seat_profiles (
                    seat_name, trades, win_rate, average_return, median_return,
                    max_drawdown, total_net_buy, active_days, style_tag, seat_type
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(seat_name)
                DO UPDATE SET
                    trades = excluded.trades,
                    win_rate = excluded.win_rate,
                    average_return = excluded.average_return,
                    median_return = excluded.median_return,
                    max_drawdown = excluded.max_drawdown,
                    total_net_buy = excluded.total_net_buy,
                    active_days = excluded.active_days,
                    style_tag = excluded.style_tag,
                    seat_type = excluded.seat_type
                """,
                [
                    (
                        profile.seat_name,
                        profile.trades,
                        profile.win_rate,
                        profile.average_return,
                        profile.median_return,
                        profile.max_drawdown,
                        profile.total_net_buy,
                        profile.active_days,
                        profile.style_tag,
                        profile.seat_type,
                    )
                    for profile in profiles.values()
                ],
            )

    def upsert_follow_signals(self, signals: list[FollowSignal]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO follow_signals (
                    trade_date, stock_code, stock_name, score, trigger_seats_json,
                    net_buy_amount, suggested_rule, risk_tags_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trade_date, stock_code)
                DO UPDATE SET
                    stock_name = excluded.stock_name,
                    score = excluded.score,
                    trigger_seats_json = excluded.trigger_seats_json,
                    net_buy_amount = excluded.net_buy_amount,
                    suggested_rule = excluded.suggested_rule,
                    risk_tags_json = excluded.risk_tags_json
                """,
                [
                    (
                        signal.trade_date.isoformat(),
                        signal.stock_code,
                        signal.stock_name,
                        signal.score,
                        json.dumps(signal.trigger_seats, ensure_ascii=False),
                        signal.net_buy_amount,
                        signal.suggested_rule,
                        json.dumps(signal.risk_tags, ensure_ascii=False),
                    )
                    for signal in signals
                ],
            )

    def upsert_simulated_trades(self, trades: list[SimulatedTrade]) -> None:
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT INTO simulated_trades (
                    trade_date, stock_code, stock_name, seat_name, buy_rule, buy_date,
                    buy_price, sell_date, sell_price, holding_days, return_pct,
                    failure_reason
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(trade_date, stock_code, seat_name, buy_rule, buy_date, holding_days)
                DO UPDATE SET
                    sell_date = excluded.sell_date,
                    sell_price = excluded.sell_price,
                    return_pct = excluded.return_pct,
                    failure_reason = excluded.failure_reason
                """,
                [
                    (
                        trade.trade_date.isoformat(),
                        trade.stock_code,
                        trade.stock_name,
                        trade.seat_name,
                        trade.buy_rule,
                        trade.buy_date.isoformat(),
                        trade.buy_price,
                        trade.sell_date.isoformat(),
                        trade.sell_price,
                        trade.holding_days,
                        trade.return_pct,
                        trade.failure_reason,
                    )
                    for trade in trades
                ],
            )

    def list_dragon_tiger_records(self) -> list[DragonTigerRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, market, stock_code, stock_name, reason, seat_name,
                       buy_amount, sell_amount
                FROM dragon_tiger_records
                ORDER BY trade_date, stock_code, seat_name
                """
            ).fetchall()
        return [_record_from_row(row) for row in rows]

    def list_dragon_tiger_records_by_date(self, trade_date: date) -> list[DragonTigerRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, market, stock_code, stock_name, reason, seat_name,
                       buy_amount, sell_amount
                FROM dragon_tiger_records
                WHERE trade_date = ?
                ORDER BY stock_code, seat_name
                """,
                (trade_date.isoformat(),),
            ).fetchall()
        return [_record_from_row(row) for row in rows]

    def list_dragon_tiger_records_by_stock(
        self, stock_code: str, trade_date: date
    ) -> list[DragonTigerRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, market, stock_code, stock_name, reason, seat_name,
                       buy_amount, sell_amount
                FROM dragon_tiger_records
                WHERE stock_code = ? AND trade_date = ?
                ORDER BY seat_name
                """,
                (stock_code, trade_date.isoformat()),
            ).fetchall()
        return [_record_from_row(row) for row in rows]

    def list_price_bars(self) -> list[PriceBar]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, stock_code, open_price, high_price, low_price,
                       close_price, volume
                FROM price_bars
                ORDER BY stock_code, trade_date
                """
            ).fetchall()
        return [_bar_from_row(row) for row in rows]

    def list_price_bars_by_stock(self, stock_code: str) -> list[PriceBar]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, stock_code, open_price, high_price, low_price,
                       close_price, volume
                FROM price_bars
                WHERE stock_code = ?
                ORDER BY trade_date
                """,
                (stock_code,),
            ).fetchall()
        return [_bar_from_row(row) for row in rows]

    def list_follow_signals(self, trade_date: date | None = None) -> list[FollowSignal]:
        params: tuple[str, ...] = ()
        where = ""
        if trade_date is not None:
            where = "WHERE trade_date = ?"
            params = (trade_date.isoformat(),)
        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT trade_date, stock_code, stock_name, score, trigger_seats_json,
                       net_buy_amount, suggested_rule, risk_tags_json
                FROM follow_signals
                {where}
                ORDER BY score DESC
                """,
                params,
            ).fetchall()
        return [_signal_from_row(row) for row in rows]

    def list_follow_signals_by_stock(
        self, stock_code: str, trade_date: date
    ) -> list[FollowSignal]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, stock_code, stock_name, score, trigger_seats_json,
                       net_buy_amount, suggested_rule, risk_tags_json
                FROM follow_signals
                WHERE stock_code = ? AND trade_date = ?
                """,
                (stock_code, trade_date.isoformat()),
            ).fetchall()
        return [_signal_from_row(row) for row in rows]

    def list_simulated_trades_by_stock(self, stock_code: str) -> list[SimulatedTrade]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT trade_date, stock_code, stock_name, seat_name, buy_rule, buy_date,
                       buy_price, sell_date, sell_price, holding_days, return_pct,
                       failure_reason
                FROM simulated_trades
                WHERE stock_code = ?
                ORDER BY trade_date DESC, holding_days
                """,
                (stock_code,),
            ).fetchall()
        return [_simulated_trade_from_row(row) for row in rows]

    def list_seat_profiles_by_names(self, seat_names: list[str]) -> list[SeatProfile]:
        if not seat_names:
            return []
        placeholders = ",".join("?" for _ in seat_names)
        with self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT seat_name, trades, win_rate, average_return, median_return,
                       max_drawdown, total_net_buy, active_days, style_tag, seat_type
                FROM seat_profiles
                WHERE seat_name IN ({placeholders})
                """,
                seat_names,
            ).fetchall()
        return [_seat_profile_from_row(row) for row in rows]

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        finally:
            conn.close()


def _record_from_row(row: sqlite3.Row | tuple) -> DragonTigerRecord:
    return DragonTigerRecord(
        trade_date=date.fromisoformat(row[0]),
        market=row[1],
        stock_code=row[2],
        stock_name=row[3],
        reason=row[4],
        seat_name=row[5],
        buy_amount=row[6],
        sell_amount=row[7],
    )


def _bar_from_row(row: sqlite3.Row | tuple) -> PriceBar:
    return PriceBar(
        trade_date=date.fromisoformat(row[0]),
        stock_code=row[1],
        open_price=row[2],
        high_price=row[3],
        low_price=row[4],
        close_price=row[5],
        volume=row[6],
    )


def _signal_from_row(row: sqlite3.Row | tuple) -> FollowSignal:
    return FollowSignal(
        trade_date=date.fromisoformat(row[0]),
        stock_code=row[1],
        stock_name=row[2],
        score=row[3],
        trigger_seats=tuple(json.loads(row[4])),
        net_buy_amount=row[5],
        suggested_rule=row[6],
        risk_tags=tuple(json.loads(row[7])),
    )


def _simulated_trade_from_row(row: sqlite3.Row | tuple) -> SimulatedTrade:
    return SimulatedTrade(
        trade_date=date.fromisoformat(row[0]),
        stock_code=row[1],
        stock_name=row[2],
        seat_name=row[3],
        buy_rule=row[4],
        buy_date=date.fromisoformat(row[5]),
        buy_price=row[6],
        sell_date=date.fromisoformat(row[7]),
        sell_price=row[8],
        holding_days=row[9],
        return_pct=row[10],
        failure_reason=row[11] or "",
    )


def _seat_profile_from_row(row: sqlite3.Row | tuple) -> SeatProfile:
    seat_type = row[9] if len(row) > 9 else "游资"
    return SeatProfile(
        seat_name=row[0],
        trades=row[1],
        win_rate=row[2],
        average_return=row[3],
        median_return=row[4],
        max_drawdown=row[5],
        total_net_buy=row[6],
        active_days=row[7],
        style_tag=row[8],
        seat_type=seat_type,
    )
