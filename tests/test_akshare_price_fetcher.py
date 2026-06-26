import os
import unittest
from datetime import date
from unittest import mock

import pandas as pd

from dragon_tiger.data_sources.akshare_price_fetcher import fetch_price_bars
from dragon_tiger.exceptions import DataSourceUnavailable


_HIST_DF = pd.DataFrame(
    [
        {
            "日期": "2026-06-24",
            "开盘": 5.00,
            "收盘": 5.10,
            "最高": 5.20,
            "最低": 4.95,
            "成交量": 1000000,
        },
        {
            "日期": "2026-06-25",
            "开盘": 5.10,
            "收盘": 5.30,
            "最高": 5.40,
            "最低": 5.05,
            "成交量": 1200000,
        },
    ]
)


class AksharePriceFetcherTests(unittest.TestCase):
    def setUp(self) -> None:
        self._env_patch = mock.patch.dict(os.environ, {"DRAGON_TIGER_AKSHARE_INTERVAL": "0"})
        self._env_patch.start()

    def tearDown(self) -> None:
        self._env_patch.stop()

    @mock.patch("akshare.stock_zh_a_hist")
    def test_fetch_maps_fields_correctly(self, mock_hist):
        mock_hist.return_value = _HIST_DF
        bars = fetch_price_bars("000100", date(2026, 6, 24), date(2026, 6, 25))
        self.assertEqual(len(bars), 2)
        first = bars[0]
        self.assertEqual(first.stock_code, "000100")
        self.assertEqual(first.trade_date, date(2026, 6, 24))
        self.assertAlmostEqual(first.open_price, 5.00)
        self.assertAlmostEqual(first.high_price, 5.20)
        self.assertAlmostEqual(first.low_price, 4.95)
        self.assertAlmostEqual(first.close_price, 5.10)
        self.assertAlmostEqual(first.volume, 1000000)
        self.assertEqual(bars[0].trade_date < bars[1].trade_date, True)

    @mock.patch("akshare.stock_zh_a_hist")
    def test_returns_empty_on_no_data(self, mock_hist):
        mock_hist.return_value = pd.DataFrame()
        bars = fetch_price_bars("000100", date(2026, 6, 24), date(2026, 6, 25))
        self.assertEqual(bars, [])

    @mock.patch("akshare.stock_zh_a_hist", side_effect=ConnectionError("network"))
    def test_raises_on_network_failure(self, _mock_hist):
        with self.assertRaises(DataSourceUnavailable):
            fetch_price_bars("000100", date(2026, 6, 24), date(2026, 6, 25))

    @mock.patch("akshare.stock_zh_a_hist")
    def test_raises_on_column_drift(self, mock_hist):
        mock_hist.return_value = pd.DataFrame([{"日期": "2026-06-24", "开盘": 5.0}])
        with self.assertRaises(DataSourceUnavailable) as ctx:
            fetch_price_bars("000100", date(2026, 6, 24), date(2026, 6, 25))
        self.assertIn("收盘", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
