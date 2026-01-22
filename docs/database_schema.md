# Database Schema (SQLite + SQLAlchemy)

## Conventions
- IDs: TEXT (UUIDs)
- Timestamps: UTC ISO 8601 stored as TEXT
- Enums: TEXT with CHECK constraints
- JSON: TEXT (SQLite JSON1 when available)
- Positions are current-state only (one row per portfolio_id + symbol)

## Tables

```
portfolios
  id TEXT PK
  name TEXT NOT NULL
  base_capital REAL NOT NULL
  created_at TEXT NOT NULL
  updated_at TEXT NOT NULL
```

```
broker_credentials
  id TEXT PK
  portfolio_id TEXT NOT NULL FK -> portfolios.id
  broker TEXT NOT NULL
  api_key TEXT NOT NULL
  secret TEXT NOT NULL
  token TEXT NOT NULL
  created_at TEXT NOT NULL
  rotated_at TEXT
  is_active INTEGER NOT NULL
```

```
strategies
  id TEXT PK
  name TEXT NOT NULL UNIQUE
  description TEXT
  created_at TEXT NOT NULL
  is_active INTEGER NOT NULL
```

```
strategy_configurations
  id TEXT PK
  strategy_id TEXT NOT NULL FK -> strategies.id
  scope TEXT NOT NULL                  -- GLOBAL/PORTFOLIO/RUN
  portfolio_id TEXT FK -> portfolios.id
  run_id TEXT FK -> run_sessions.id
  version INTEGER NOT NULL
  name TEXT
  config_json TEXT NOT NULL            -- JSON
  created_at TEXT NOT NULL
  updated_at TEXT NOT NULL
  is_active INTEGER NOT NULL
```

```
run_sessions
  id TEXT PK
  mode TEXT NOT NULL                   -- BACKTEST/PAPER/LIVE
  portfolio_id TEXT FK -> portfolios.id
  timeframe TEXT
  data_source TEXT
  strategies TEXT                      -- JSON array
  started_at TEXT NOT NULL
  ended_at TEXT
  metadata TEXT                        -- JSON
```

```
run_cycles
  id TEXT PK
  run_id TEXT NOT NULL FK -> run_sessions.id
  cycle_ts TEXT NOT NULL
  cycle_index INTEGER
  UNIQUE(run_id, cycle_ts)
```

```
run_strategies
  run_id TEXT NOT NULL FK -> run_sessions.id
  strategy_id TEXT NOT NULL FK -> strategies.id
  config_id TEXT FK -> strategy_configurations.id
  priority INTEGER
  enabled INTEGER NOT NULL
  PRIMARY KEY(run_id, strategy_id)
```

```
signals
  id TEXT PK
  run_id TEXT FK -> run_sessions.id
  cycle_id TEXT FK -> run_cycles.id
  portfolio_id TEXT FK -> portfolios.id
  strategy_id TEXT FK -> strategies.id
  strategy_config_id TEXT FK -> strategy_configurations.id
  strategy_name TEXT NOT NULL
  symbol TEXT NOT NULL
  direction TEXT NOT NULL
  entry_low REAL NOT NULL
  entry_high REAL NOT NULL
  invalidation_price REAL NOT NULL
  confidence TEXT NOT NULL
  timestamp TEXT NOT NULL
  tags TEXT                             -- JSON array
```

```
risk_decisions
  id TEXT PK
  signal_id TEXT NOT NULL FK -> signals.id UNIQUE
  approved INTEGER NOT NULL
  reason TEXT NOT NULL
  quantity INTEGER NOT NULL
  risk_amount REAL NOT NULL
  stop_distance REAL NOT NULL
  portfolio_risk_pct_after REAL NOT NULL
  symbol_risk_pct_after REAL NOT NULL
```

```
position_intents
  id TEXT PK
  risk_decision_id TEXT NOT NULL FK -> risk_decisions.id UNIQUE
  symbol TEXT NOT NULL
  sector TEXT NOT NULL
  direction TEXT NOT NULL
  entry_price REAL NOT NULL
  stop_price REAL NOT NULL
  max_quantity INTEGER NOT NULL
  initial_quantity INTEGER NOT NULL
  status TEXT NOT NULL                  -- OPEN/CANCELLED/FILLED
  timestamp TEXT NOT NULL
```

```
portfolio_decisions
  id TEXT PK
  position_intent_id TEXT NOT NULL FK -> position_intents.id UNIQUE
  allowed INTEGER NOT NULL
  reason TEXT NOT NULL
  risk_state TEXT NOT NULL
  timestamp TEXT NOT NULL
```

```
positions
  id TEXT PK
  portfolio_id TEXT NOT NULL FK -> portfolios.id
  symbol TEXT NOT NULL
  sector TEXT NOT NULL
  direction TEXT NOT NULL
  entry_price REAL NOT NULL
  stop_price REAL NOT NULL
  max_quantity INTEGER NOT NULL
  initial_quantity INTEGER NOT NULL
  current_quantity INTEGER NOT NULL
  avg_entry_price REAL NOT NULL
  status TEXT NOT NULL                  -- OPEN/CLOSED
  opened_at TEXT NOT NULL
  closed_at TEXT
  updated_at TEXT NOT NULL
  strategy_id TEXT NOT NULL FK -> strategies.id
  strategy_config_id TEXT NOT NULL FK -> strategy_configurations.id
  UNIQUE(portfolio_id, symbol)
```

```
position_tranches
  id TEXT PK
  position_id TEXT NOT NULL FK -> positions.id
  tranche_number INTEGER NOT NULL
  quantity INTEGER NOT NULL
  entry_price REAL NOT NULL
  entry_time TEXT NOT NULL
  stop_price REAL
  strategy_name TEXT
  status TEXT NOT NULL                  -- OPEN/CLOSED
  closed_at TEXT
  updated_at TEXT NOT NULL
  UNIQUE(position_id, tranche_number)
```

```
stop_loss_events
  id TEXT PK
  position_id TEXT NOT NULL FK -> positions.id
  tranche_id TEXT FK -> position_tranches.id
  previous_stop REAL NOT NULL
  new_stop REAL NOT NULL
  reason TEXT NOT NULL
  source TEXT NOT NULL                  -- STRATEGY/MANUAL/EXECUTION
  strategy_name TEXT
  run_id TEXT FK -> run_sessions.id
  order_id TEXT FK -> orders.id
  timestamp TEXT NOT NULL
```

```
trades
  id TEXT PK
  position_intent_id TEXT FK -> position_intents.id
  portfolio_id TEXT FK -> portfolios.id
  symbol TEXT NOT NULL
  direction TEXT NOT NULL
  entry_price REAL NOT NULL
  initial_stop_price REAL NOT NULL
  current_stop_price REAL NOT NULL
  quantity INTEGER NOT NULL
  remaining_quantity INTEGER NOT NULL
  realized_pnl REAL NOT NULL
  state TEXT NOT NULL                    -- OPEN/PARTIAL/TRAILING/CLOSED
  partial_exit_count INTEGER NOT NULL
  opened_at TEXT NOT NULL
  closed_at TEXT
```

```
orders
  id TEXT PK
  trade_id TEXT FK -> trades.id
  position_intent_id TEXT FK -> position_intents.id
  portfolio_id TEXT FK -> portfolios.id
  external_order_id TEXT              -- broker/external order id
  symbol TEXT NOT NULL
  side TEXT NOT NULL
  order_type TEXT NOT NULL
  price REAL
  quantity INTEGER NOT NULL
  tag TEXT NOT NULL
  timestamp TEXT NOT NULL
```

```
execution_results
  id TEXT PK
  order_id TEXT NOT NULL FK -> orders.id
  status TEXT NOT NULL
  filled_quantity INTEGER NOT NULL
  avg_fill_price REAL
  message TEXT
  timestamp TEXT NOT NULL
```

```
event_log
  id INTEGER PK AUTOINCREMENT
  run_id TEXT FK -> run_sessions.id
  cycle_ts TEXT
  event_type TEXT NOT NULL              -- signals/risk/positions/portfolio/trades/orders/execution/stop_loss
  payload TEXT NOT NULL                 -- JSON
  created_at TEXT NOT NULL
  entity_type TEXT
  entity_id TEXT
```

```
backtests
  id TEXT PK
  portfolio_id TEXT FK -> portfolios.id
  strategy_id TEXT FK -> strategies.id
  strategy_config_id TEXT FK -> strategy_configurations.id
  strategy TEXT NOT NULL
  symbol TEXT
  timeframe TEXT
  data_source TEXT
  start_date TEXT
  end_date TEXT
  capital REAL NOT NULL
  request_json TEXT                     -- JSON
  created_at TEXT NOT NULL
```

```
backtest_metrics
  backtest_id TEXT PK FK -> backtests.id
  total_return_pct REAL NOT NULL
  cagr_pct REAL NOT NULL
  max_drawdown_pct REAL NOT NULL
  win_rate_pct REAL NOT NULL
  trades INTEGER NOT NULL
  avg_hold_days REAL NOT NULL
```

```
backtest_trades
  id TEXT PK
  backtest_id TEXT NOT NULL FK -> backtests.id
  symbol TEXT NOT NULL
  entry_time TEXT NOT NULL
  exit_time TEXT NOT NULL
  entry_price REAL NOT NULL
  exit_price REAL NOT NULL
  quantity INTEGER NOT NULL
  pnl REAL NOT NULL
  r_multiple REAL NOT NULL
```

```
backtest_equity_points
  id TEXT PK
  backtest_id TEXT NOT NULL FK -> backtests.id
  timestamp TEXT NOT NULL
  equity REAL NOT NULL
  drawdown_pct REAL NOT NULL
  point_index INTEGER NOT NULL
```

```
candles
  symbol TEXT NOT NULL
  timeframe TEXT NOT NULL
  timestamp TEXT NOT NULL
  open REAL NOT NULL
  high REAL NOT NULL
  low REAL NOT NULL
  close REAL NOT NULL
  volume REAL NOT NULL
  source TEXT NOT NULL
  PRIMARY KEY(symbol, timeframe, timestamp, source)
```

## Relationship Notes
- Each position maps to exactly one strategy and one strategy configuration.
- Positions are current-state only; history lives in event_log and stop_loss_events.
- run_strategies links runs to enabled strategies and configs.

## Constraints (Recommended)
- strategy_configurations scope checks:
  - GLOBAL -> portfolio_id IS NULL AND run_id IS NULL
  - PORTFOLIO -> portfolio_id IS NOT NULL AND run_id IS NULL
  - RUN -> run_id IS NOT NULL
- Versioning uniqueness (SQLite partial indexes):
  - UNIQUE(strategy_id, version) WHERE scope = 'GLOBAL'
  - UNIQUE(strategy_id, portfolio_id, version) WHERE scope = 'PORTFOLIO'
  - UNIQUE(strategy_id, run_id, version) WHERE scope = 'RUN'
- Ensure config belongs to strategy on positions:
  - UNIQUE(strategy_id, id) on strategy_configurations
  - FK (strategy_id, strategy_config_id) on positions -> strategy_configurations(strategy_id, id)

## Indexes (Minimum)
- signals(portfolio_id, timestamp)
- positions(portfolio_id, status)
- orders(portfolio_id, timestamp)
- execution_results(order_id) [UNIQUE if 1:1]
- stop_loss_events(position_id, timestamp)
- backtest_trades(backtest_id, entry_time)
- backtest_equity_points(backtest_id, point_index)
- candles(symbol, timeframe, timestamp) [PK]

## ERD (Mermaid)
```mermaid
erDiagram
  portfolios ||--o{ broker_credentials : has
  portfolios ||--o{ run_sessions : runs
  run_sessions ||--o{ run_cycles : cycles
  run_sessions ||--o{ run_strategies : uses
  strategies ||--o{ run_strategies : included_in
  strategies ||--o{ strategy_configurations : has
  portfolios ||--o{ strategy_configurations : portfolio_scope
  run_sessions ||--o{ strategy_configurations : run_scope
  run_cycles ||--o{ signals : emits
  strategies ||--o{ signals : origin
  strategy_configurations ||--o{ signals : config
  signals ||--|| risk_decisions : evaluated
  risk_decisions ||--|| position_intents : sized
  position_intents ||--|| portfolio_decisions : validated
  portfolios ||--o{ positions : holds
  strategies ||--o{ positions : uses
  strategy_configurations ||--o{ positions : configured_by
  positions ||--o{ position_tranches : split
  positions ||--o{ stop_loss_events : stops
  position_tranches ||--o{ stop_loss_events : tranche_stops
  position_intents ||--o{ trades : leads_to
  trades ||--o{ orders : creates
  orders ||--o{ execution_results : results
  portfolios ||--o{ orders : owns
  portfolios ||--o{ trades : owns
  run_sessions ||--o{ event_log : logs
  portfolios ||--o{ backtests : backtests
  backtests ||--|| backtest_metrics : metrics
  backtests ||--o{ backtest_trades : trades
  backtests ||--o{ backtest_equity_points : equity

  candles {
    TEXT symbol PK
    TEXT timeframe PK
    TEXT timestamp PK
    TEXT source PK
  }
```
