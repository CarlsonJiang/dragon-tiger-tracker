import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from dragon_tiger.dsa_adapter import (
    build_dragon_tiger_block,
    get_dragon_tiger_context,
    is_enabled,
    run_daily_pipeline,
)
from dragon_tiger.models import DragonTigerRecord, PriceBar


def _make_records() -> list[DragonTigerRecord]:
    return [
        DragonTigerRecord(
            trade_date=date(2026, 6, 25),
            market="SZSE",
            stock_code="000100",
            stock_name="TCL科技",
            reason="日涨幅偏离值达到7%",
            seat_name="深股通专用",
            buy_amount=910_827_676.53,
            sell_amount=814_149_475.04,
        ),
        DragonTigerRecord(
            trade_date=date(2026, 6, 25),
            market="SZSE",
            stock_code="000100",
            stock_name="TCL科技",
            reason="日涨幅偏离值达到7%",
            seat_name="机构专用",
            buy_amount=333_262_861.37,
            sell_amount=0.0,
        ),
    ]


def _make_bars() -> list[PriceBar]:
    return [
        PriceBar(
            trade_date=date(2026, 6, 25),
            stock_code="000100",
            open_price=5.00,
            high_price=5.50,
            low_price=4.90,
            close_price=5.34,
            volume=100_000_000,
        ),
        PriceBar(
            trade_date=date(2026, 6, 26),
            stock_code="000100",
            open_price=5.40,
            high_price=5.60,
            low_price=5.30,
            close_price=5.50,
            volume=90_000_000,
        ),
    ]


class DsaAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test.db"
        self._env_patch = mock.patch.dict(
            os.environ,
            {"DRAGON_TIGER_ENABLED": "true", "DRAGON_TIGER_DB_PATH": str(self.db_path)},
        )
        self._env_patch.start()

    def tearDown(self) -> None:
        self._env_patch.stop()
        self._tmpdir.cleanup()

    def test_is_enabled_reads_env(self) -> None:
        self.assertTrue(is_enabled())
        with mock.patch.dict(os.environ, {"DRAGON_TIGER_ENABLED": "false"}):
            self.assertFalse(is_enabled())

    @mock.patch("dragon_tiger.dsa_adapter.load_dragon_tiger", return_value=_make_records())
    def test_run_daily_pipeline_returns_summary(self, _mock_load):
        summary = run_daily_pipeline(date(2026, 6, 25), bars=_make_bars())
        self.assertEqual(summary["trade_date"], "2026-06-25")
        self.assertEqual(summary["records_imported"], 2)
        self.assertGreaterEqual(summary["signals_generated"], 1)
        self.assertGreaterEqual(summary["trades_simulated"], 0)

    @mock.patch("dragon_tiger.dsa_adapter.load_dragon_tiger", return_value=_make_records())
    def test_get_dragon_tiger_context_returns_records(self, _mock_load):
        run_daily_pipeline(date(2026, 6, 25), bars=_make_bars())

        context = get_dragon_tiger_context("000100", date(2026, 6, 25))

        self.assertIsNotNone(context)
        self.assertEqual(context["status"], "available")
        self.assertEqual(len(context["records"]), 2)
        self.assertEqual(context["records"][0]["stock_code"], "000100")
        self.assertIsNotNone(context["follow_signal"])
        self.assertEqual(context["follow_signal"]["stock_code"], "000100")

    @mock.patch("dragon_tiger.dsa_adapter.load_dragon_tiger", return_value=_make_records())
    def test_build_block_has_required_fields(self, _mock_load):
        run_daily_pipeline(date(2026, 6, 25), bars=_make_bars())

        block = build_dragon_tiger_block("000100", date(2026, 6, 25))

        self.assertEqual(block["source"], "dragon_tiger")
        self.assertEqual(block["status"], "available")
        self.assertIn("records", block["data"])
        self.assertIn("seat_profiles", block["data"])
        self.assertIn("follow_signal", block["data"])
        self.assertIn("simulated_trades", block["data"])

    @mock.patch("dragon_tiger.dsa_adapter.load_dragon_tiger", return_value=[])
    def test_build_block_no_data(self, _mock_load):
        block = build_dragon_tiger_block("999999", date(2026, 6, 25))
        self.assertEqual(block["status"], "no_data")
        self.assertEqual(block["data"], {})


if __name__ == "__main__":
    unittest.main()
