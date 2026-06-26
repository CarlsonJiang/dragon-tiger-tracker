"""dragon-tiger-tracker 本地运行入口（参考 DSA 本地部署模式）。

常用命令：
    python main.py --webui-only          # 仅启动 WebUI（Swagger API 界面）
    python main.py --webui               # 启动 WebUI 并执行一次当日 pipeline
    python main.py --pipeline 2026-06-26 # 执行指定日期的龙虎榜 pipeline
    python main.py --stocks 000100,600519 --date 2026-06-26  # 查询指定股票龙虎榜
    python main.py --debug               # 调试模式（详细日志）
    python main.py --dry-run             # 试运行（不写库）
    python main.py --schedule            # 每日定时执行（默认 18:00）
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path


def _setup_env() -> None:
    """从 .env 文件加载环境变量（若存在）。"""
    env_path = Path(__file__).parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="dragon-tiger-tracker 本地运行入口（A股龙虎榜席位跟踪，纸货回测）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--debug", action="store_true", help="调试模式：输出详细日志")
    parser.add_argument("--dry-run", action="store_true", help="试运行：只抓取不入库（pipeline 仍会打印摘要）")
    parser.add_argument("--webui-only", action="store_true", help="仅启动 WebUI（http://127.0.0.1:8000）")
    parser.add_argument("--webui", action="store_true", help="启动 WebUI 并在启动时执行一次当日 pipeline")
    parser.add_argument("--pipeline", metavar="YYYY-MM-DD", help="执行指定日期的龙虎榜 pipeline（抓取→入库→画像→评分→模拟）")
    parser.add_argument("--stocks", metavar="CODE1,CODE2", help="查询指定股票的龙虎榜（需配合 --date）")
    parser.add_argument("--date", metavar="YYYY-MM-DD", help="查询日期（配合 --stocks）")
    parser.add_argument("--market-review", action="store_true", help="市场概览：最近 5 个交易日的龙虎榜统计")
    parser.add_argument("--schedule", action="store_true", help="定时模式：每个交易日 18:00 自动执行 pipeline")
    parser.add_argument("--serve-only", action="store_true", help="仅启动 API 服务（与 --webui-only 等价）")
    parser.add_argument("--host", default="127.0.0.1", help="WebUI 监听地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=8000, help="WebUI 监听端口（默认 8000）")
    return parser.parse_args()


def _run_pipeline(trade_date_str: str, dry_run: bool = False) -> dict:
    """执行 pipeline 并打印摘要。"""
    from dragon_tiger.dsa_adapter import run_daily_pipeline

    parsed_date = datetime.strptime(trade_date_str, "%Y-%m-%d").date()
    print(f"[pipeline] 开始执行 {parsed_date} 龙虎榜 pipeline ...")
    start = time.time()
    if dry_run:
        print("[pipeline] dry-run 模式：将抓取数据但不写入数据库")
        os.environ["DRAGON_TIGER_DRY_RUN"] = "1"
    result = run_daily_pipeline(parsed_date)
    elapsed = time.time() - start
    print(f"[pipeline] 完成，耗时 {elapsed:.1f}s")
    print(f"[pipeline] 摘要：{result}")
    return result


def _query_stocks(stock_codes: list[str], trade_date_str: str) -> None:
    """查询指定股票的龙虎榜数据。"""
    from dragon_tiger.dsa_adapter import get_dragon_tiger_context

    parsed_date = datetime.strptime(trade_date_str, "%Y-%m-%d").date()
    for code in stock_codes:
        print(f"[query] {code} @ {parsed_date}")
        ctx = get_dragon_tiger_context(code, parsed_date)
        if ctx is None:
            print(f"  → 无龙虎榜数据")
        else:
            import json
            print(f"  → {json.dumps(ctx, ensure_ascii=False, indent=2, default=str)[:500]}")
        print()


def _market_review() -> None:
    """市场概览：最近 5 个交易日的龙虎榜统计。"""
    from dragon_tiger.storage import TradingStore

    db_path = os.getenv("DRAGON_TIGER_DB_PATH", "data/dragon_tiger.db")
    store = TradingStore(Path(db_path))
    store.init_schema()
    today = date.today()
    print(f"[market-review] 最近 5 个交易日的龙虎榜统计（{today - timedelta(days=7)} ~ {today}）：")
    for i in range(7, 0, -1):
        d = today - timedelta(days=i)
        records = store.list_dragon_tiger_records_by_date(d)
        if records:
            seats = set()
            for r in records:
                seats.update(buyer.seat_name for buyer in r.buyers)
                seats.update(seller.seat_name for seller in r.sellers)
            print(f"  {d}: {len(records)} 只股票上榜，涉及 {len(seats)} 个席位")


def _serve_webui(host: str, port: int, run_pipeline_first: bool = False) -> None:
    """启动 FastAPI WebUI（Swagger 界面）。"""
    if run_pipeline_first:
        today_str = date.today().strftime("%Y-%m-%d")
        print(f"[webui] 启动前先执行今日 ({today_str}) pipeline ...")
        try:
            _run_pipeline(today_str)
        except Exception as exc:
            print(f"[webui] pipeline 失败（不阻塞 WebUI 启动）：{exc}")

    try:
        import uvicorn
    except ImportError:
        print("[webui] 缺少 uvicorn，正在安装：pip install uvicorn[standard]")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "uvicorn[standard]"])
        import uvicorn

    print(f"[webui] 启动中 → http://{host}:{port}/docs")
    print(f"[webui] API 根路径 → http://{host}:{port}/")
    print("[webui] 按 Ctrl+C 停止")
    uvicorn.run("app.main:app", host=host, port=port, reload=False)


def _schedule_loop() -> None:
    """定时模式：每个交易日 18:00 执行 pipeline。"""
    print("[schedule] 定时模式启动，每个交易日 18:00 自动执行 pipeline（Ctrl+C 退出）")
    while True:
        now = datetime.now()
        target = now.replace(hour=18, minute=0, second=0, microsecond=0)
        if now >= target:
            target = target + timedelta(days=1)
        # 跳过周末
        while target.weekday() >= 5:
            target = target + timedelta(days=1)
        wait_secs = (target - now).total_seconds()
        print(f"[schedule] 下次执行：{target}，等待 {wait_secs/3600:.1f} 小时")
        time.sleep(wait_secs)
        try:
            _run_pipeline(date.today().strftime("%Y-%m-%d"))
        except Exception as exc:
            print(f"[schedule] pipeline 失败：{exc}")


def main() -> int:
    _setup_env()
    args = _parse_args()

    log_level = logging.DEBUG if args.debug else logging.INFO
    logging.basicConfig(level=log_level, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    if args.webui_only or args.serve_only:
        _serve_webui(args.host, args.port, run_pipeline_first=False)
        return 0

    if args.webui:
        _serve_webui(args.host, args.port, run_pipeline_first=True)
        return 0

    if args.pipeline:
        _run_pipeline(args.pipeline, dry_run=args.dry_run)
        return 0

    if args.stocks:
        if not args.date:
            print("[error] --stocks 必须配合 --date 使用")
            return 1
        _query_stocks([s.strip() for s in args.stocks.split(",")], args.date)
        return 0

    if args.market_review:
        _market_review()
        return 0

    if args.schedule:
        _schedule_loop()
        return 0

    # 无参数：打印帮助
    _parse_args.__wrapped__ if hasattr(_parse_args, "__wrapped__") else None
    print("dragon-tiger-tracker — A股龙虎榜席位跟踪（纸货回测）\n")
    print("常用命令：")
    print("  python main.py --webui-only          启动 WebUI（推荐首次使用）")
    print("  python main.py --pipeline 2026-06-26 执行指定日期 pipeline")
    print("  python main.py --stocks 000100 --date 2026-06-26  查询指定股票")
    print("  python main.py --market-review       最近 5 个交易日概览")
    print("  python main.py --schedule            每日 18:00 定时执行")
    print("  python main.py --help                查看完整参数")
    return 0


if __name__ == "__main__":
    sys.exit(main())
