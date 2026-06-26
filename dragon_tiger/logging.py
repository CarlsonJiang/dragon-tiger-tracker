"""龙虎榜模块结构化审计日志。

供 DSA 审计链路消费。日志名 dragon_tiger，DSA 可挂接自己的 handler。
默认不配置 handler，遵循 library logging 最佳实践（由应用层配置）。
"""

from __future__ import annotations

import logging

_logger = logging.getLogger("dragon_tiger")


def get_logger() -> logging.Logger:
    """返回 dragon_tiger 模块 logger。"""
    return _logger
