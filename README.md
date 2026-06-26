# dragon-tiger-tracker

A股龙虎榜席位跟踪模块，作为 [daily_stock_analysis (DSA)](https://github.com/ZhuLinsen/daily_stock_analysis) 的特色功能模块独立分发。

跟踪知名游资/机构/北向席位的龙虎榜进出、构建席位画像（胜率/均收益/最大回撤/风格标签）、评分跟单候选、产出模拟跟单结果。**全程纸货，不连接券商、不执行实盘。**

## 特性

- **零 API key**：数据源用 akshare 抓取沪深交所龙虎榜明细，无需任何密钥
- **席位画像**：按席位聚合胜率、均收益、最大回撤、净买入、活跃天数，自动打风格标签
- **席位分类**：机构专用 → 机构；沪深股通 → 北向；其余 → 游资
- **共现网络**：统计席位两两共现，识别联动席位
- **评分信号**：`40*胜率 + 120*均收益 + 2*流动性 + 共振加分`，带风险标签
- **模拟跟单**：次日开盘买入、持有 N 日收盘卖出，幂等回测
- **DSA 适配**：`dsa_adapter` 提供 `is_enabled` / `build_dragon_tiger_block` / `run_daily_pipeline`，可注入 DSA 的 AnalysisContextPack
- **健壮数据层**：akshare 限流 + 指数退避重试 + 列名漂移防护 + SQLite 缓存，CSV 兜底
- **行情自给**：可自动抓取上榜股票近 45 日 K 线，无需外部传入行情即可跑通模拟跟单
- **审计日志**：`dragon_tiger` logger 输出结构化 pipeline 审计 trail

## 安装

```bash
pip install -e .
# 或从 GitHub 安装
pip install git+https://github.com/OWNER/dragon-tiger-tracker.git@v0.3.0
```

## 独立使用

```python
from datetime import date
from dragon_tiger.dsa_adapter import run_daily_pipeline, build_dragon_tiger_block

# 跑当日龙虎榜 pipeline（自动抓取 + 入库 + 画像 + 评分 + 模拟）
summary = run_daily_pipeline(date(2026, 6, 25))
print(summary)

# 获取某股的龙虎榜上下文（DSA block 格式）
block = build_dragon_tiger_block("000100", date(2026, 6, 25))
print(block["status"], block["data"].keys())
```

## 配置（环境变量）

| 变量 | 默认 | 说明 |
|---|---|---|
| `DRAGON_TIGER_ENABLED` | `false` | DSA 集成总开关 |
| `DRAGON_TIGER_DB_PATH` | `data/dragon_tiger.db` | 独立 SQLite 路径 |
| `DRAGON_TIGER_AKSHARE_INTERVAL` | `0.3` | akshare 调用间隔（秒），防限流 |

## 作为 DSA 特色模块集成

见 [INTEGRATION.md](INTEGRATION.md)。

## 测试

```bash
python -m unittest discover -s tests -v
```

## 许可证

MIT，见 [LICENSE](LICENSE)。
