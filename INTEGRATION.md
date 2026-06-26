# DSA 集成指南

本文档面向 [daily_stock_analysis (DSA)](https://github.com/ZhuLinsen/daily_stock_analysis) 的维护者，说明如何把 `dragon-tiger-tracker` 作为特色功能模块接入。集成模式模仿 DSA 已有的 AlphaSift 范式：独立 pip 包 + `dsa_adapter` + service 层 + 开关。

## 1. 安装龙虎榜包

在 DSA 仓库的 `.env` 配置安装规格：

```env
DRAGON_TIGER_ENABLED=false
DRAGON_TIGER_INSTALL_SPEC=git+https://github.com/<你的用户名>/dragon-tiger-tracker.git@v0.3.0
DRAGON_TIGER_DB_PATH=data/dragon_tiger.db
```

DSA 启动时按 `DRAGON_TIGER_INSTALL_SPEC` 安装该包，开关默认关闭。

## 2. 新增 DSA 服务层

在 DSA 仓库 `src/services/dragon_tiger_service.py`，懒加载封装：

```python
def get_dragon_tiger_block_for_stock(stock_code, trade_date):
    if not _is_enabled():
        return None
    from dragon_tiger.dsa_adapter import build_dragon_tiger_block
    return build_dragon_tiger_block(stock_code, trade_date)

def run_daily_dragon_tiger_pipeline(trade_date):
    if not _is_enabled():
        return None
    from dragon_tiger.dsa_adapter import run_daily_pipeline
    return run_daily_pipeline(trade_date)
```

## 3. 注入 AnalysisContextPack

修改 DSA 的 `src/services/analysis_context_builder.py`，在 pack 组装时加入 `dragon_tiger` block：

```python
if dragon_tiger_enabled:
    block = dragon_tiger_service.get_dragon_tiger_block_for_stock(stock_code, trade_date)
    if block:
        pack["dragon_tiger"] = block
```

`dragon_tiger` block schema（来自 `build_dragon_tiger_block`）：

```json
{
  "status": "available | no_data",
  "source": "dragon_tiger",
  "data": {
    "records": [...],          // 席位买卖明细
    "seat_profiles": [...],    // 席位画像（含 seat_type: 机构/北向/游资）
    "follow_signal": {...},    // 评分信号
    "simulated_trades": [...], // 历史模拟跟单
    "seat_network": [...]      // 席位共现关系
  }
}
```

## 4. 调度接入

修改 DSA 的 `main.py` 或调度入口，在每日分析前预跑龙虎榜 pipeline：

```python
if dragon_tiger_enabled:
    dragon_tiger_service.run_daily_dragon_tiger_pipeline(trade_date)
```

这样后续个股分析时，`analysis_context_builder` 能从龙虎榜 SQLite 查到当日数据注入 pack。

## 5. 策略 skill

在 DSA 的 `strategies/dragon_tiger_seat.yaml` 声明策略，让 Agent 问股能从龙虎榜席位视角分析（详见仓库根规划文档 Phase 5）。

## 隔离与幂等

- 龙虎榜用独立 SQLite（`DRAGON_TIGER_DB_PATH`），不与 DSA 主库混
- 所有表 `ON CONFLICT DO UPDATE`，重复运行不产生脏数据
- `DRAGON_TIGER_ENABLED=false` 时完全不影响 DSA 原有流程
- akshare 抓取有缓存，同日重复调用直接读库
