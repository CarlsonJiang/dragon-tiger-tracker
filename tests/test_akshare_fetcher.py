import os
import unittest
from datetime import date
from unittest import mock

import pandas as pd

from dragon_tiger.data_sources import load_dragon_tiger
from dragon_tiger.data_sources.akshare_fetcher import fetch_dragon_tiger_records
from dragon_tiger.exceptions import DataSourceUnavailable
from dragon_tiger.models import DragonTigerRecord


_SAMPLE_LIST = pd.DataFrame(
    [
        {
            "代码": "000100",
            "名称": "TCL科技",
            "上榜原因": "日涨幅偏离值达到7%的前5只证券",
        }
    ]
)

_BUY_DF = pd.DataFrame(
    [
        {
            "交易营业部名称": "深股通专用",
            "买入金额": 910827676.53,
            "卖出金额": 814149475.04,
        },
        {
            "交易营业部名称": "机构专用",
            "买入金额": 333262861.37,
            "卖出金额": 0.0,
        },
    ]
)

_SELL_DF = pd.DataFrame(
    [
        {
            "交易营业部名称": "深股通专用",
            "买入金额": 910827676.53,
            "卖出金额": 814149475.04,
        },
        {
            "交易营业部名称": "机构专用",
            "买入金额": 200800851.70,
            "卖出金额": 123792670.50,
        },
    ]
)


class AkshareFetcherTests(unittest.TestCase):
    def setUp(self) -> None:
        # 禁用限流延迟，加速测试
        self._env_patch = mock.patch.dict(os.environ, {"DRAGON_TIGER_AKSHARE_INTERVAL": "0"})
        self._env_patch.start()

    def tearDown(self) -> None:
        self._env_patch.stop()

    @mock.patch("akshare.stock_lhb_stock_detail_em")
    @mock.patch("akshare.stock_lhb_detail_em")
    def test_fetch_maps_fields_correctly(self, mock_list, mock_detail):
        mock_list.return_value = _SAMPLE_LIST
        mock_detail.side_effect = [_BUY_DF, _SELL_DF]

        records = fetch_dragon_tiger_records(date(2026, 6, 25))

        self.assertEqual(len(records), 3)
        first = records[0]
        self.assertEqual(first.stock_code, "000100")
        self.assertEqual(first.stock_name, "TCL科技")
        self.assertEqual(first.market, "SZSE")
        self.assertEqual(first.reason, "日涨幅偏离值达到7%的前5只证券")
        self.assertEqual(first.seat_name, "深股通专用")
        self.assertAlmostEqual(first.buy_amount, 910827676.53)
        self.assertAlmostEqual(first.sell_amount, 814149475.04)

    @mock.patch("akshare.stock_lhb_detail_em")
    def test_returns_empty_on_no_data(self, mock_list):
        mock_list.return_value = pd.DataFrame()
        records = fetch_dragon_tiger_records(date(2026, 6, 28))
        self.assertEqual(records, [])

    @mock.patch("akshare.stock_lhb_detail_em", side_effect=ConnectionError("network"))
    def test_raises_on_network_failure(self, _mock_list):
        with self.assertRaises(DataSourceUnavailable):
            fetch_dragon_tiger_records(date(2026, 6, 25))

    @mock.patch("akshare.stock_lhb_detail_em")
    def test_load_dragon_tiger_falls_back_to_csv(self, mock_list):
        mock_list.side_effect = ConnectionError("network")
        records = load_dragon_tiger(
            date(2026, 6, 25),
            csv_fallback="sample_data/dragon_tiger_records.csv",
        )
        self.assertGreaterEqual(len(records), 3)

    @mock.patch("akshare.stock_lhb_detail_em")
    def test_load_dragon_tiger_raises_without_fallback(self, mock_list):
        mock_list.side_effect = ConnectionError("network")
        with self.assertRaises(DataSourceUnavailable):
            load_dragon_tiger(date(2026, 6, 25))

    @mock.patch("akshare.stock_lhb_detail_em")
    def test_raises_on_column_drift(self, mock_list):
        mock_list.return_value = pd.DataFrame(
            [{"代码": "000100", "名称": "TCL科技"}]  # 缺"上榜原因"
        )
        with self.assertRaises(DataSourceUnavailable) as ctx:
            fetch_dragon_tiger_records(date(2026, 6, 25))
        self.assertIn("上榜原因", str(ctx.exception))

    @mock.patch("akshare.stock_lhb_stock_detail_em")
    @mock.patch("akshare.stock_lhb_detail_em")
    def test_cache_store_short_circuits_network(self, mock_list, mock_detail):
        from dragon_tiger.storage import TradingStore
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            store = TradingStore(Path(tmp) / "cache.db")
            store.init_schema()
            # 预置一条缓存记录
            store.upsert_dragon_tiger_records(
                [
                    DragonTigerRecord(
                        trade_date=date(2026, 6, 25),
                        market="SZSE",
                        stock_code="000100",
                        stock_name="TCL科技",
                        reason="cached",
                        seat_name="机构专用",
                        buy_amount=100.0,
                        sell_amount=0.0,
                    )
                ]
            )
            records = fetch_dragon_tiger_records(date(2026, 6, 25), cache_store=store)
            mock_list.assert_not_called()
            mock_detail.assert_not_called()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0].reason, "cached")


if __name__ == "__main__":
    unittest.main()
