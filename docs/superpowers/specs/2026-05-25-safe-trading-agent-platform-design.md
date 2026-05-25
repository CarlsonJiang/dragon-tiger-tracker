# Safe Trading Agent Platform - Design v0.1

Date: 2026-05-25

Status: Draft for review

Workspace: `C:\Users\Carls\Documents\Trading`

Primary upstream references:
- `TauricResearch/TradingAgents`: https://github.com/TauricResearch/TradingAgents
- `anthropics/financial-services`: https://github.com/anthropics/financial-services

## 1. Design Decision

Build a new project shell in this workspace and borrow the strongest patterns from both upstream repositories:

- Use `TradingAgents` as the model for multi-agent market research, analyst debate, structured portfolio signal generation, checkpoints, and decision memory.
- Use `anthropics/financial-services` as the model for file-based financial skills, connector abstraction, human review gates, headless orchestration, and security guardrails.
- Add a new deterministic risk and execution layer that neither project should be assumed to provide for real-money trading.

The first version must be a research, backtesting, monitoring, and paper-trading system. It must not place live orders by default.

## 2. User And Risk Context

The target user is a mainland China national user who wants fully automated monitoring and strategy assistance across possible asset classes, while prioritizing financial safety.

Important implications:

- Do not claim guaranteed profit, guaranteed capital safety, or guaranteed loss prevention.
- Treat live trading, broker API permissions, cross-border investing, crypto/Web3 access, custody, taxation, and compliance as high-risk areas that require current verification before enabling.
- Codex is a development and supervision assistant, not the always-on runtime. Continuous monitoring must run in a separate local daemon, VPS, cloud worker, or managed automation service.
- The default path is backtest -> paper trading -> sandbox/live simulation -> small-scope live trading only after explicit manual approval and compliance review.

## 3. Goals

The platform should:

1. Run unattended monitoring when Codex is closed.
2. Produce auditable market analysis and trade-intent proposals.
3. Support multiple analyst roles: technical, fundamentals, news, sentiment, macro/sector, and risk.
4. Normalize LLM output into structured signals before any downstream decision.
5. Enforce deterministic pre-trade risk checks before paper or live execution.
6. Start with paper trading and local logs.
7. Keep all live broker adapters disabled until explicitly configured.
8. Preserve every decision, data snapshot reference, model output, risk rejection, and simulated order in an audit trail.

## 4. Non-Goals For v0.1

The first version will not:

- Execute real-money trades.
- Support crypto, Web3, NFT, leverage, margin, options, futures, short selling, or high-frequency trading.
- Let an LLM directly place, cancel, resize, or modify broker orders.
- Promise financial safety or positive returns.
- Depend on paid institutional data providers such as FactSet, CapIQ, LSEG, or Morningstar.
- Build a polished production UI before the core pipeline is testable.

## 5. Upstream Lessons

### TradingAgents

Useful patterns to adopt:

- Multi-agent role decomposition: market, sentiment, news, fundamentals, trader, risk team, portfolio manager.
- LangGraph-style workflow orchestration with resumable checkpoints.
- Structured decision outputs such as `Buy`, `Overweight`, `Hold`, `Underweight`, and `Sell`.
- Decision memory and later reflection against realized returns.
- Configurable LLM providers and model tiers.
- Saved per-run state and logs.

Limitations to address before real trading:

- It is framed as a research framework, not a regulated execution system.
- Data quality depends heavily on chosen vendors.
- LLM reasoning is non-deterministic and cannot be trusted as an execution authority.
- The portfolio decision signal is not the same as a validated order ticket.

### anthropics/financial-services

Useful patterns to adopt:

- File-based agents and skills that are easy to inspect, version, and customize.
- Explicit human sign-off for financial work product.
- Connector-first architecture for financial data providers.
- Headless managed-agent cookbooks and orchestration examples.
- Security posture for untrusted documents and schema-validated handoffs.
- Clear separation between drafting analysis and approving action.

Limitations to address for this project:

- It does not execute trades.
- Many connectors target enterprise data vendors that may require paid subscriptions.
- The workflows are broader financial-services workflows, not a retail automated-trading runtime.

## 6. Proposed Architecture

```mermaid
flowchart TD
    Scheduler["Scheduler / daemon"] --> Universe["Asset universe"]
    Scheduler --> DataHub["Data connector layer"]
    DataHub --> ResearchGraph["Multi-agent research graph"]
    ResearchGraph --> SignalNormalizer["Structured signal normalizer"]
    SignalNormalizer --> PolicyGate["Compliance and policy gate"]
    PolicyGate --> RiskEngine["Deterministic risk engine"]
    RiskEngine --> PaperBroker["Paper broker"]
    RiskEngine --> LiveGateway["Live execution gateway - disabled by default"]
    PaperBroker --> AuditLog["Audit log and decision memory"]
    LiveGateway --> AuditLog
    AuditLog --> Reflection["Outcome reflection"]
    Reflection --> ResearchGraph
    RiskEngine --> Alerts["Alerts and manual review"]
```

### Runtime Layer

Runs outside Codex so monitoring continues when Codex is closed.

Initial options:

- Local Windows scheduled task for development.
- Docker container for reproducible paper-trading runs.
- VPS/cloud worker for 24-hour monitoring if the local machine may sleep or disconnect.

### Data Connector Layer

Provide a common interface for market data, fundamentals, news, and portfolio state.

Initial prototype sources:

- Local CSV fixtures for deterministic tests.
- `yfinance` or equivalent public market data for paper research.
- Manual watchlist files for asset universe configuration.

Future adapters:

- Broker account positions and order status.
- China A-share data provider, if compliant and available.
- Paid institutional data connectors only after subscription and access are confirmed.

### Research Graph

Inspired by `TradingAgents`.

Agent roles:

- Technical Analyst: price trend, volatility, liquidity, indicators.
- Fundamentals Analyst: company or ETF fundamentals where applicable.
- News Analyst: market news and macro events.
- Sentiment Analyst: social/news sentiment only when data source is reliable.
- Bull Researcher and Bear Researcher: structured debate.
- Trader: converts research into a trade-intent proposal.
- Risk Analyst: critiques the proposal.
- Portfolio Manager: emits a structured portfolio signal.

The research graph only emits a `TradeIntent`. It cannot directly emit a broker order.

### Skills And Workflow Layer

Inspired by `financial-services`.

Use markdown/YAML files to define reusable skills:

- `sector-overview`
- `earnings-review`
- `risk-review`
- `portfolio-rebalance-review`
- `trade-ticket-review`
- `post-trade-review`

Each skill should include:

- Purpose
- Inputs
- Workflow
- Output schema
- Guardrails
- Human review rules

### Policy Gate

The policy gate blocks instruments and actions that are outside the configured allowed scope.

Initial default policy:

- Allowed mode: paper trading only.
- Allowed assets: manually approved liquid equities or ETFs.
- Blocked assets: crypto, NFT, Web3 tokens, margin, leveraged products, options, futures, short selling.
- Blocked actions: live order placement, auto-increase of max position, self-modifying strategy code.

### Deterministic Risk Engine

The risk engine is ordinary code, not an LLM.

It validates:

- Asset is on the allowlist.
- Strategy is enabled.
- Market is open or order type is appropriate.
- Max single-position exposure is respected.
- Max total portfolio exposure is respected.
- Max daily loss and max drawdown thresholds are respected.
- Cooldown period after loss or repeated signal flip is respected.
- Order size is within configured notional and share limits.
- Slippage and price bounds are acceptable.
- Duplicate order idempotency key has not been used.
- Kill switch is not active.

Possible result:

- `approved_for_paper`
- `rejected`
- `requires_manual_review`
- `blocked_by_policy`

### Execution Gateway

The execution gateway receives only risk-approved order tickets.

Initial gateway:

- Paper broker that simulates fills, slippage, fees, and position state.

Future live gateway:

- Broker-specific adapter.
- Read-only account sync before order permissions.
- Trade-size hard caps enforced outside the broker.
- Live mode requires explicit config, separate secrets, and manual approval.

### Audit, Memory, And Reflection

Every run should persist:

- Data source references and timestamps.
- Agent reports.
- Structured signal.
- Risk-engine decision and reason codes.
- Paper/live order ticket.
- Fill simulation or broker response.
- Post-trade outcome.
- Reflection notes for later strategy review.

This adopts the useful decision-memory pattern from `TradingAgents` but keeps it separate from trade execution.

## 7. Core Data Contracts

### TradeIntent

Produced by the research graph.

Fields:

- `asset_id`
- `asset_type`
- `signal`: `buy`, `overweight`, `hold`, `underweight`, or `sell`
- `confidence`
- `time_horizon`
- `rationale`
- `entry_price_hint`
- `stop_loss_hint`
- `position_sizing_hint`
- `source_run_id`

### RiskDecision

Produced by the deterministic risk engine.

Fields:

- `decision`: `approved_for_paper`, `rejected`, `requires_manual_review`, or `blocked_by_policy`
- `reason_codes`
- `max_allowed_notional`
- `max_allowed_quantity`
- `risk_snapshot`
- `review_required_by`

### OrderTicket

Produced only after risk approval.

Fields:

- `order_id`
- `asset_id`
- `side`
- `quantity`
- `order_type`
- `limit_price`
- `time_in_force`
- `mode`: `paper` or `live`
- `risk_decision_id`
- `idempotency_key`

## 8. Strategy Governance

Strategies should be configuration-driven where possible.

LLM agents may:

- Explain market conditions.
- Propose a signal.
- Suggest risk factors.
- Suggest strategy parameter changes for human review.

LLM agents may not:

- Directly edit enabled production strategy config.
- Bypass policy gates.
- Increase live trading limits.
- Create broker orders.
- Disable risk controls.

Parameter changes should follow:

1. Proposal generated.
2. Backtest or paper simulation run.
3. Risk report generated.
4. User approval required.
5. Config version updated.
6. Audit log records the change.

## 9. Deployment Model

Codex is used for:

- Development.
- Code review.
- Strategy review.
- Log analysis.
- Manual design changes.

The always-on system is:

- `trading-daemon`: scheduled monitor and job runner.
- `research-worker`: runs multi-agent analysis.
- `risk-worker`: validates trade intent.
- `paper-broker`: simulates execution.
- `audit-store`: SQLite in v0.1, Postgres later if needed.
- `alerts`: local log first, then email/Slack/Feishu/Telegram if configured.

If the local computer is off or asleep, local monitoring stops. True 24-hour monitoring requires a VPS, cloud worker, or another always-on machine.

## 10. Recommended MVP Phases

### Phase 0 - Design And Repo Scaffold

Deliverables:

- This design document.
- Project README.
- Python package skeleton.
- Config examples.
- Risk policy examples.
- Test fixture data.

### Phase 1 - Research And Paper Signal

Deliverables:

- Watchlist config.
- Data connector interface.
- Local/public market data adapter.
- Minimal research graph.
- Structured `TradeIntent`.
- Saved run reports.

### Phase 2 - Risk Engine And Paper Broker

Deliverables:

- Deterministic pre-trade risk engine.
- Paper broker and position ledger.
- Audit log.
- Kill switch.
- Daily loss and exposure caps.
- Unit tests for rejection paths.

### Phase 3 - Backtesting And Reflection

Deliverables:

- Historical replay runner.
- Performance report.
- Max drawdown, win rate, turnover, exposure, and slippage metrics.
- Decision memory and outcome reflection.

### Phase 4 - Broker Read-Only Integration

Deliverables:

- Broker account sync in read-only mode.
- Position reconciliation.
- No live order permission yet.
- Compliance checklist for broker/API/market selection.

### Phase 5 - Live Trading Pilot

Deliverables:

- One broker adapter.
- Manual approval gate.
- Very small notional cap.
- Asset allowlist.
- Live kill switch.
- Daily review report.

This phase is blocked until legal, compliance, tax, broker, and account constraints are verified.

## 11. Initial Technical Choices

Recommended stack:

- Python 3.13 if directly importing `TradingAgents`; otherwise Python 3.12+ is acceptable.
- Pydantic for schemas.
- LangGraph or equivalent graph orchestration for the research layer.
- SQLite for v0.1 audit and paper ledger.
- APScheduler or a simple daemon loop for local scheduled jobs.
- YAML or TOML for strategy and risk policy config.
- Pytest for unit and integration tests.
- Docker later, after local CLI behavior is stable.

Recommended repository shape:

```text
docs/
  superpowers/specs/
  sources/
src/
  trading_platform/
    data/
    research/
    skills/
    policy/
    risk/
    execution/
    audit/
    daemon/
tests/
config/
  watchlists/
  risk_policies/
  strategies/
```

## 12. Security And Compliance Guardrails

Minimum guardrails:

- No secrets in git.
- `.env` ignored by default.
- API keys loaded only from environment or secret manager.
- Broker live-trading keys stored separately from read-only keys.
- Default config cannot place live orders.
- All instrument classes disabled unless explicitly allowed.
- All external documents and web content treated as untrusted data.
- Agent handoffs must use allowlisted targets and schema validation.
- Every order ticket must include an idempotency key.
- Manual kill switch must be checked before every execution attempt.

Mainland China user-specific guardrails:

- Do not make crypto/Web3/NFT trading a default path.
- Do not enable cross-border or live broker workflows without current regulatory and platform verification.
- A-share programmatic trading rules must be checked before any real A-share trading workflow is enabled.
- Keep tax, foreign exchange, account qualification, and custody questions outside the code path until verified.

## 13. First Implementation Recommendation

Start with a narrow paper-trading MVP:

- Asset universe: 3-10 liquid ETFs or large-cap equities chosen manually.
- Mode: paper only.
- Frequency: daily or hourly, not high-frequency.
- Strategy: signal aggregation plus strict risk caps.
- Output: research report, trade intent, risk decision, simulated order, and daily summary.

The first code milestone should prove the pipeline can reject unsafe actions before it proves it can trade.

## 14. Open Decisions For User Review

These choices should be confirmed before implementation:

1. First asset universe: U.S. ETFs, A-share ETFs in simulation, or both in paper-only mode.
2. Runtime target: local Windows scheduled task first, or Docker-first.
3. LLM provider: OpenAI, Anthropic, local Ollama, or China-accessible providers.
4. Alert channel: local logs only, email, Feishu, Telegram, or another channel.
5. Broker target for future read-only integration, if any.

## 15. Approval Gate

Implementation should not start until this draft is reviewed and the first MVP scope is approved.

Suggested default MVP scope:

- Paper-only.
- No live broker adapter.
- No crypto/Web3/NFT.
- No leverage or derivatives.
- Local SQLite audit log.
- Deterministic risk engine before paper execution.
