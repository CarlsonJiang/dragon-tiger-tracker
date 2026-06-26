from __future__ import annotations


class DataSourceUnavailable(RuntimeError):
    """数据源不可用时抛出，由上层决定是否回退到兜底数据源。"""
