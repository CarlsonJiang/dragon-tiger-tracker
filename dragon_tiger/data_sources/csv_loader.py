from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from ..models import DragonTigerRecord, PriceBar


def load_dragon_tiger_csv(path: str | Path) -> list[DragonTigerRecord]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file)
        return [
            DragonTigerRecord(
                trade_date=date.fromisoformat(row["trade_date"]),
                market=row["market"],
                stock_code=row["stock_code"],
                stock_name=row["stock_name"],
                reason=row["reason"],
                seat_name=row["seat_name"],
                buy_amount=float(row["buy_amount"]),
                sell_amount=float(row["sell_amount"]),
            )
            for row in rows
        ]


def load_price_bars_csv(path: str | Path) -> list[PriceBar]:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as file:
        rows = csv.DictReader(file)
        return [
            PriceBar(
                trade_date=date.fromisoformat(row["trade_date"]),
                stock_code=row["stock_code"],
                open_price=float(row["open_price"]),
                high_price=float(row["high_price"]),
                low_price=float(row["low_price"]),
                close_price=float(row["close_price"]),
                volume=float(row["volume"]),
            )
            for row in rows
        ]
