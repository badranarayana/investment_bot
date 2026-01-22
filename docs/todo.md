# TODO

- [ ] Wire LIVE execution to a real broker adapter with order reconciliation. Usage: LIVE mode sends broker orders and reconciles open/filled/cancelled state on restart.
- [ ] Add idempotent order tags, retry/backoff, and cancel-on-timeout recovery. Usage: repeated submissions do not duplicate orders; retries back off; timeouts cancel and log.
- [ ] Enforce portfolio/global kill-switch and max loss/drawdown limits. Usage: breach triggers halt and blocks new orders.
- [ ] Validate data integrity (timestamps, gaps, corporate actions). Usage: reject or skip cycles with invalid candles; adjust for splits/dividends.
- [ ] Move credentials to env/secret manager; remove hard-coded flags. Usage: app reads broker secrets from environment or secret store only.
- [ ] Add structured logs, metrics, and alerting for critical events. Usage: log decisions/orders; emit alerts on rejects, drawdowns, and errors.
- [ ] Add end-to-end tests for backtest/paper/live and failure scenarios. Usage: simulate network drops, partial fills, and risk blocks.
- [ ] Ensure backtest parity with live costs, slippage, and fills. Usage: reuse the same fee model and fill logic across modes.
- [ ] Add operational safety tools (dry-run, manual halt/resume). Usage: run pipeline without execution; operator can halt or resume trading.
- [ ] Surface risk state, kill-switch, and last-cycle status in UI. Usage: dashboard shows status badges and last-run timestamps.
