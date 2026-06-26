import tempfile
import unittest
from datetime import date
from pathlib import Path

from dragon_tiger.models import DragonTigerRecord
from dragon_tiger.storage import TradingStore


class TradingStoreTests(unittest.TestCase):
    def test_upserts_dragon_tiger_records_without_duplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "trading.db"
            store = TradingStore(db_path)
            store.init_schema()

            record = DragonTigerRecord(
                trade_date=date(2026, 1, 2),
                market="SSE",
                stock_code="600001",
                stock_name="测试股份",
                reason="日涨幅偏离值达到7%",
                seat_name="国泰君安上海江苏路",
                buy_amount=20_000_000,
                sell_amount=1_000_000,
            )

            store.upsert_dragon_tiger_records([record, record])

            records = store.list_dragon_tiger_records()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].net_amount, 19_000_000)


if __name__ == "__main__":
    unittest.main()
