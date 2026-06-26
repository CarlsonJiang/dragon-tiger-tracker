import unittest

from dragon_tiger.data_sources.csv_loader import load_dragon_tiger_csv, load_price_bars_csv


class CsvLoaderTests(unittest.TestCase):
    def test_loads_bundled_csv_samples(self) -> None:
        records = load_dragon_tiger_csv("sample_data/dragon_tiger_records.csv")
        bars = load_price_bars_csv("sample_data/price_bars.csv")

        self.assertGreaterEqual(len(records), 3)
        self.assertGreaterEqual(len(bars), 10)
        self.assertEqual(records[0].stock_code, "600001")

    def test_record_fields_parsed_correctly(self) -> None:
        records = load_dragon_tiger_csv("sample_data/dragon_tiger_records.csv")
        first = records[0]
        self.assertEqual(first.market, "SSE")
        self.assertEqual(first.stock_name, "测试股份")
        self.assertGreater(first.buy_amount, 0)
        self.assertEqual(first.net_amount, first.buy_amount - first.sell_amount)


if __name__ == "__main__":
    unittest.main()
