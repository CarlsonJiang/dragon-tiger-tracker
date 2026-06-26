import unittest
from datetime import date

from dragon_tiger.analytics import (
    build_seat_network,
    build_seat_profiles,
    classify_seat,
    score_follow_signals,
    simulate_follow_trades,
)
from dragon_tiger.models import DragonTigerRecord, PriceBar


def make_record(
    day: date,
    code: str,
    name: str,
    seat: str,
    buy: float,
    sell: float = 0,
) -> DragonTigerRecord:
    return DragonTigerRecord(
        trade_date=day,
        market="SSE",
        stock_code=code,
        stock_name=name,
        reason="龙虎榜测试",
        seat_name=seat,
        buy_amount=buy,
        sell_amount=sell,
    )


class AnalyticsTests(unittest.TestCase):
    def test_simulates_next_open_follow_trade_returns(self) -> None:
        records = [
            make_record(date(2026, 1, 2), "600001", "测试股份", "强势席位", 10_000_000)
        ]
        bars = [
            PriceBar(date(2026, 1, 2), "600001", 10.0, 10.5, 9.8, 10.2, 1_000_000),
            PriceBar(date(2026, 1, 5), "600001", 10.0, 11.2, 9.9, 11.0, 1_200_000),
            PriceBar(date(2026, 1, 6), "600001", 11.1, 12.0, 11.0, 12.0, 1_300_000),
        ]

        trades = simulate_follow_trades(records, bars, holding_days=(1, 2))

        self.assertEqual(len(trades), 2)
        self.assertEqual(trades[0].buy_rule, "next_open")
        self.assertAlmostEqual(trades[0].return_pct, 0.10, places=4)
        self.assertAlmostEqual(trades[1].return_pct, 0.20, places=4)

    def test_builds_profiles_and_scores_strong_seat_confluence_higher(self) -> None:
        records = [
            make_record(date(2026, 1, 2), "600001", "测试股份", "强势席位A", 10_000_000),
            make_record(date(2026, 1, 2), "600001", "测试股份", "强势席位B", 8_000_000),
            make_record(date(2026, 1, 2), "600002", "回撤股份", "弱势席位", 9_000_000),
        ]
        bars = [
            PriceBar(date(2026, 1, 2), "600001", 10.0, 10.5, 9.8, 10.2, 1_000_000),
            PriceBar(date(2026, 1, 5), "600001", 10.0, 11.2, 9.9, 11.0, 1_200_000),
            PriceBar(date(2026, 1, 2), "600002", 10.0, 10.2, 9.8, 10.0, 700_000),
            PriceBar(date(2026, 1, 5), "600002", 10.0, 10.1, 8.8, 9.0, 900_000),
        ]

        profiles = build_seat_profiles(records, bars)
        signals = score_follow_signals(records, profiles)

        self.assertGreater(profiles["强势席位A"].win_rate, profiles["弱势席位"].win_rate)
        self.assertEqual(signals[0].stock_code, "600001")
        self.assertGreater(signals[0].score, signals[-1].score)
        self.assertIn("多个强席位共振", signals[0].risk_tags)

    def test_classify_seat_by_name(self) -> None:
        self.assertEqual(classify_seat("机构专用"), "机构")
        self.assertEqual(classify_seat("沪股通专用"), "北向")
        self.assertEqual(classify_seat("深股通专用"), "北向")
        self.assertEqual(classify_seat("某某证券股份有限公司"), "游资")

    def test_profiles_carry_seat_type(self) -> None:
        records = [
            make_record(date(2026, 1, 2), "600001", "测试股份", "机构专用", 10_000_000),
            make_record(date(2026, 1, 2), "600001", "测试股份", "深股通专用", 8_000_000),
        ]
        bars = [
            PriceBar(date(2026, 1, 2), "600001", 10.0, 10.5, 9.8, 10.2, 1_000_000),
            PriceBar(date(2026, 1, 5), "600001", 10.0, 11.2, 9.9, 11.0, 1_200_000),
        ]
        profiles = build_seat_profiles(records, bars)
        self.assertEqual(profiles["机构专用"].seat_type, "机构")
        self.assertEqual(profiles["深股通专用"].seat_type, "北向")

    def test_build_seat_network_finds_co_occurrences(self) -> None:
        records = [
            make_record(date(2026, 1, 2), "600001", "测试股份", "席位A", 10_000_000),
            make_record(date(2026, 1, 2), "600001", "测试股份", "席位B", 8_000_000),
            make_record(date(2026, 1, 9), "600002", "另一只", "席位A", 9_000_000),
            make_record(date(2026, 1, 9), "600002", "另一只", "席位B", 7_000_000),
            make_record(date(2026, 1, 16), "600003", "第三只", "席位A", 5_000_000),
            make_record(date(2026, 1, 16), "600003", "第三只", "席位C", 4_000_000),
        ]
        links = build_seat_network(records)
        # A-B 共现 2 次（>=2 保留）；A-C 共现 1 次（过滤）
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].seat_a, "席位A")
        self.assertEqual(links[0].seat_b, "席位B")
        self.assertEqual(links[0].co_occurrences, 2)


if __name__ == "__main__":
    unittest.main()
