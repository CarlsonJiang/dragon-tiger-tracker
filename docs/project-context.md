# Trading Project Context

Date: 2026-05-25

This file preserves the project state, user requirements, and continuity notes so the project remains usable after moving from `C:\Users\Carls\Documents\Trading` to a new location.

## User Goal

The user wants an automated financial-trading system with the highest feasible automation level and the least ongoing manual intervention.

Target capability:

- Always-on monitoring outside Codex.
- Automatic market/data collection.
- Automatic research and strategy evaluation.
- Automatic strategy parameter review.
- Automatic paper trading first.
- Future broker/exchange execution through APIs only after explicit enablement.
- Logging, auditability, state recovery, and reporting.

## User Profile And Constraints

The user stated they are a mainland China national user and is interested in automated financial trading across possible markets, including A-shares, U.S. stocks, Web3, NFT, or other financial instruments.

Standing constraints retained for future work:

- The user prioritizes financial safety and wants risk-control-first design.
- Do not imply guaranteed profit, guaranteed capital safety, or guaranteed loss prevention.
- Treat live trading, broker/API permissions, cross-border investing, crypto/Web3 access, custody, taxation, and compliance as high-risk topics requiring current verification before implementation.
- Codex itself is not an always-on runtime when closed. Persistent monitoring requires a local daemon, VPS, cloud worker, broker-side automation, or managed automation platform.
- Prefer paper trading, backtesting, sandbox/live simulation, position limits, kill switches, audit logs, and manual approval gates before real-money automation.

## Upstream Projects Being Studied

### TauricResearch/TradingAgents

Repository: https://github.com/TauricResearch/TradingAgents

Useful ideas:

- Multi-agent financial research graph.
- Analyst roles for technical, sentiment, news, and fundamentals.
- Bull/bear debate, trader, risk, and portfolio manager roles.
- Structured outputs such as Buy, Overweight, Hold, Underweight, Sell.
- Checkpoint resume and decision memory.
- Multi-provider LLM configuration.

### anthropics/financial-services

Repository: https://github.com/anthropics/financial-services

Useful ideas:

- File-based agents and skills.
- Financial workflow templates.
- Connector abstraction through MCP-style integrations.
- Human review gates.
- Headless managed-agent orchestration pattern.
- Security handling for untrusted documents and schema-validated handoffs.

## Current Project State

The current repository is a new project shell. No trading code has been implemented yet.

Committed work:

- `docs/superpowers/specs/2026-05-25-safe-trading-agent-platform-design.md`

The design document defines:

- Project goals and non-goals.
- Architecture inspired by the two upstream repositories.
- Paper-trading-first MVP.
- Deterministic policy and risk engine.
- Research graph, skill layer, execution gateway, audit log, and daemon runtime.
- Initial data contracts: `TradeIntent`, `RiskDecision`, and `OrderTicket`.
- MVP phases from scaffold to paper trading and future broker read-only/live pilot.

## Automation Direction

Lowest user-intervention path:

- Self-hosted cloud or VPS trading daemon.
- Broker/exchange API credentials.
- LLM API credentials.
- Optional data and alert-provider credentials.

The system should run independently of Codex. Codex is used to build, inspect, improve, and troubleshoot the system.

Minimum credential groups for a future automated prototype:

- LLM API key.
- Broker or exchange API key/secret.
- Optional market data API key.
- Optional notification channel token.

## Migration Notes

This project was requested to move from:

- `C:\Users\Carls\Documents\Trading`

To:

- `D:\Coding Project\Trading`

After the target copy is verified, the source C-drive project folder should be cleared to release disk space.
