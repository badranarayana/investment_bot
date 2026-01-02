# ✅ WEEK 9 — BACKTESTING ENGINE (FINAL CODEX SPECS)

---

## 1. Objective (Week-9 Deliverable)

By the end of Week-9, the system must have:

- A **deterministic backtesting engine** that:
  - Replays historical data candle-by-candle
  - Uses the **same engines as live trading**
  - Produces reproducible performance results
- Full unit-test coverage
- No shortcuts or look-ahead bias

This engine answers:

> “If I had traded this system exactly as designed, what would have happened?”

---

## 2. Core Philosophy (NON-NEGOTIABLE)

Backtesting must:

- Use real engine logic (no simplified math)
- Respect strict time ordering
- Enforce all risk and portfolio rules
- Be fully reproducible

Backtesting must NEVER:

❌ Peek into future candles  
❌ Bypass risk or portfolio engines  
❌ Optimize parameters internally  
❌ Modify strategy behavior  

---

## 3. Folder Structure (FIXED)

```
backtesting/
├── __init__.py
├── engine.py
├── event_loop.py
├── broker_simulator.py
├── execution_simulator.py
├── metrics.py
├── models.py
└── tests/
    ├── test_event_loop.py
    ├── test_execution_simulator.py
    ├── test_broker_simulator.py
    ├── test_metrics.py
```

---

## 4. Core Components

### 4.1 Backtest Engine (`engine.py`)
**Orchestrator**

API:
```
run_backtest(
    symbols,
    timeframe,
    start_date,
    end_date,
    config
) -> BacktestResult
```

---

### 4.2 Event Loop (`event_loop.py`)
**Heart of the system**

Event order per candle:
1. Market Data update  
2. Indicator update  
3. Strategy signal generation  
4. Risk Engine validation  
5. Position & Tranche logic  
6. Portfolio checks  
7. Trade Lifecycle updates  
8. Execution simulation  
9. Metrics update  

---

### 4.3 Broker Simulator (`broker_simulator.py`)
Simulates fills, slippage, and commissions.

Rules:
- Market orders fill at next candle open
- Limit orders fill only if touched
- Slippage is fixed and deterministic

API:
```
simulate_fill(order, candle) -> Fill
```

---

### 4.4 Execution Simulator (`execution_simulator.py`)
Manages order lifecycle.

API:
```
process_orders(trade_updates, candle)
```

---

## 5. Data Models (`models.py`)

### Order
```
symbol: str
side: BUY | SELL
order_type: MARKET | LIMIT
price: float | None
quantity: int
timestamp: datetime
```

### Fill
```
symbol: str
price: float
quantity: int
timestamp: datetime
```

### TradeRecord
```
symbol: str
entry_time: datetime
exit_time: datetime
entry_price: float
exit_price: float
quantity: int
pnl: float
r_multiple: float
```

### BacktestResult
```
trades: List[TradeRecord]
equity_curve: List[float]
metrics: Dict[str, float]
```

---

## 6. Metrics Engine (`metrics.py`)

Must compute:
- Total Return
- CAGR
- Max Drawdown
- Win Rate
- Profit Factor
- Expectancy
- Average R
- SQN

API:
```
calculate_metrics(trades, equity_curve) -> Dict
```

---

## 7. Determinism Rules

- No randomness
- Fixed slippage
- Same inputs → same outputs
- No system time usage

---

## 8. Error Handling

- Missing candles → Exception
- Out-of-order timestamps → Exception
- Negative capital → Hard stop
- Execution inconsistency → Exception

---

## 9. Unit Tests (MANDATORY)

- Event loop ordering
- Broker fill logic
- Order lifecycle
- Metric correctness

Framework: **pytest**

---

## 10. Explicit Prohibitions

❌ Strategy shortcuts  
❌ Risk bypass  
❌ Perfect-fill assumptions  
❌ Parameter optimization  
❌ Live broker APIs  

---

## 11. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Backtesting Engine exactly as specified.
Reuse existing engines without modification.
Ensure strict time ordering and determinism.
Write full pytest unit tests.

This backtester must be production-grade and reproducible.
```

---

## Status
**Document State:** FROZEN
