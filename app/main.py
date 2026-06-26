"""FastAPI 应用主入口。

暴露 dragon_tiger 包的核心查询能力为 HTTP API，供 Vercel Serverless Functions 部署。
所有端点仅消费 dragon_tiger.dsa_adapter 的公共 API，不修改核心库。
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from importlib.metadata import PackageNotFoundError, version as pkg_version
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Path as FPath
from fastapi.middleware.cors import CORSMiddleware

from dragon_tiger.dsa_adapter import (
    build_dragon_tiger_block,
    get_dragon_tiger_context,
    is_enabled,
    run_daily_pipeline,
)
from dragon_tiger.exceptions import DataSourceUnavailable
from dragon_tiger.storage import TradingStore

try:
    dragon_tiger_version = pkg_version("dragon-tiger-tracker")
except PackageNotFoundError:
    dragon_tiger_version = "0.0.0+unknown"

logger = logging.getLogger("dragon_tiger.web")

app = FastAPI(
    title="dragon-tiger-tracker API",
    description="A股龙虎榜席位跟踪模块的 HTTP 入口（纸货，不连接券商）",
    version=dragon_tiger_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _parse_date(value: str) -> date:
    """将 YYYY-MM-DD 字符串解析为 date，失败时抛 422。"""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid date format: {value} (expected YYYY-MM-DD)") from exc


def _get_store() -> TradingStore:
    import os
    db_path = os.getenv("DRAGON_TIGER_DB_PATH", "data/dragon_tiger.db")
    return TradingStore(Path(db_path))


@app.get("/", tags=["meta"])
def root() -> dict[str, Any]:
    """根路径：项目信息与启用状态。"""
    return {
        "name": "dragon-tiger-tracker",
        "version": dragon_tiger_version,
        "enabled": is_enabled(),
        "docs": "/docs",
        "paper_only": True,
    }


@app.get("/api/health", tags=["meta"])
def health() -> dict[str, str]:
    """健康检查端点。"""
    return {"status": "ok"}


@app.get("/api/dragon-tiger/block/{stock_code}/{trade_date}", tags=["dragon-tiger"])
def get_block(
    stock_code: str = FPath(..., description="股票代码，如 000100"),
    trade_date: str = FPath(..., description="交易日期 YYYY-MM-DD"),
) -> dict[str, Any]:
    """构建 DSA AnalysisContextPack 的 dragon_tiger block。"""
    parsed_date = _parse_date(trade_date)
    try:
        return build_dragon_tiger_block(stock_code, parsed_date)
    except DataSourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"Data source unavailable: {exc}") from exc
    except Exception as exc:
        logger.exception("get_block failed stock=%s date=%s", stock_code, trade_date)
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc


@app.get("/api/dragon-tiger/context/{stock_code}/{trade_date}", tags=["dragon-tiger"])
def get_context(
    stock_code: str = FPath(..., description="股票代码"),
    trade_date: str = FPath(..., description="交易日期 YYYY-MM-DD"),
) -> dict[str, Any]:
    """获取指定股票在指定日期的龙虎榜原始上下文。"""
    parsed_date = _parse_date(trade_date)
    try:
        context = get_dragon_tiger_context(stock_code, parsed_date)
    except DataSourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"Data source unavailable: {exc}") from exc
    except Exception as exc:
        logger.exception("get_context failed stock=%s date=%s", stock_code, trade_date)
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc
    if context is None:
        raise HTTPException(status_code=404, detail="No dragon tiger data for this stock/date")
    return context


@app.post("/api/dragon-tiger/pipeline/{trade_date}", tags=["dragon-tiger"])
def run_pipeline(
    trade_date: str = FPath(..., description="交易日期 YYYY-MM-DD"),
) -> dict[str, Any]:
    """执行龙虎榜日 pipeline（抓取→入库→画像→评分→模拟）。

    警告：长任务，Vercel Serverless 免费版可能 10s 超时。
    建议本地执行 pipeline 后再通过 GET 端点查询 SQLite。
    """
    parsed_date = _parse_date(trade_date)
    try:
        return run_daily_pipeline(parsed_date)
    except DataSourceUnavailable as exc:
        raise HTTPException(status_code=503, detail=f"Data source unavailable: {exc}") from exc
    except Exception as exc:
        logger.exception("run_pipeline failed date=%s", trade_date)
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc


@app.get("/api/seats/{seat_name}", tags=["seats"])
def get_seat_profile(seat_name: str = FPath(..., description="席位名称")) -> dict[str, Any]:
    """查询席位画像（胜率/均收益/最大回撤/风格标签等）。"""
    try:
        store = _get_store()
        store.init_schema()
        profiles = store.list_seat_profiles_by_names([seat_name])
    except Exception as exc:
        logger.exception("get_seat_profile failed seat=%s", seat_name)
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc
    if not profiles:
        raise HTTPException(status_code=404, detail="Seat profile not found")
    from dataclasses import asdict
    return asdict(profiles[0])


@app.get("/api/signals/{stock_code}/{trade_date}", tags=["signals"])
def get_signals(
    stock_code: str = FPath(..., description="股票代码"),
    trade_date: str = FPath(..., description="交易日期 YYYY-MM-DD"),
) -> dict[str, Any]:
    """查询指定股票在指定日期的跟单信号列表。"""
    parsed_date = _parse_date(trade_date)
    try:
        store = _get_store()
        store.init_schema()
        signals = store.list_follow_signals_by_stock(stock_code, parsed_date)
    except Exception as exc:
        logger.exception("get_signals failed stock=%s date=%s", stock_code, trade_date)
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc
    if not signals:
        raise HTTPException(status_code=404, detail="No follow signals for this stock/date")
    from dataclasses import asdict
    return asdict(signals[0])
