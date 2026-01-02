# ✅ END-TO-END ENGINE WIRING
## FINAL CODEX SPEC (SYSTEM ORCHESTRATION LAYER)

---

## 1. Objective

Implement a **single, authoritative orchestration layer** that:

- Wires **all engines together**
- Enforces **correct execution order**
- Prevents **cross-engine responsibility violations**
- Enables **BACKTEST / PAPER / LIVE** using the same engine code

This layer answers:

> “How does the entire trading system run as one deterministic machine?”

---

## 2. Absolute Rules (NON-NEGOTIABLE)

The orchestration layer MUST:

- Be the **only place** where engines interact
- Enforce strict execution order
- Use **only defined contracts** between engines
- Support BACKTEST / PAPER / LIVE via configuration
- Be testable end-to-end

The orchestration layer MUST NEVER:

❌ Contain strategy logic  
❌ Modify risk, position, or execution decisions  
❌ Bypass any engine  
❌ Contain broker-specific logic  
❌ Store hidden state  

Violation = system invalid.

---

## 3. File & Ownership (FIXED)

```
app/
└── system_runner.py
```

Rules:
- This file owns **system flow**
- No engine may import another engine
- Engines may only be imported here

---

## 4. Engine Initialization Order (STRICT)

```
1. Config Loader
2. Market Data Engine
3. Indicator Engine
4. Strategy Engine
5. Risk Engine
6. Position & Tranche Engine
7. Portfolio Engine
8. Trade Lifecycle Engine
9. Execution Engine
10. State Store / Persistence
```

Startup failure of any engine → abort system.

---

## 5. Supported Runtime Modes

```
BACKTEST
PAPER
LIVE
```

- Mode selected once at startup
- Immutable during runtime

---

## 6. Mode-to-Engine Mapping

| Engine | BACKTEST | PAPER | LIVE |
|------|----------|-------|------|
| Market Data | Historical | Live feed | Live feed |
| Execution | Simulator | Paper adapter | Zerodha adapter |
| Risk / Strategy / Position | SAME CODE | SAME CODE | SAME CODE |

No mode-specific logic allowed inside engines.

---

## 7. Canonical Runtime Loop (CORE)

```
FOR each timestamp:

1. MarketData.get_data()
2. IndicatorEngine.compute()
3. StrategyEngine.generate_signals()
4. RiskEngine.evaluate()
5. PositionEngine.calculate()
6. PortfolioEngine.validate()
7. TradeLifecycleEngine.update()
8. ExecutionEngine.submit_orders()
9. Persist all outputs
```

Order is non-negotiable.

---

## 8. Engine Communication Contract

Only the following objects may pass between engines:

| From | To | Object |
|----|----|------|
| Market → Indicator | candles |
| Indicator → Strategy | indicator_values |
| Strategy → Risk | Signal |
| Risk → Position | RiskDecision |
| Position → Portfolio | PositionDecision |
| Portfolio → Lifecycle | ApprovedTrade |
| Lifecycle → Execution | ExecutionOrder |
| Execution → State | ExecutionResult |

No dicts, no globals, no mutation.

---

## 9. State Persistence (MANDATORY)

Append-only logs per cycle:

```
signals.log
risk.log
positions.log
portfolio.log
trades.log
orders.log
execution.log
```

Required for audit and replay.

---

## 10. Kill-Switch Integration (CRITICAL)

### Triggers
- Portfolio drawdown breach
- Risk Engine hard failure
- Execution inconsistency
- Manual override

### Behavior
```
→ Cancel all pending orders
→ Block new execution
→ Log reason
→ Halt system
```

Kill-switch overrides all engines.

---

## 11. Error Handling Policy

### HARD FAIL
- Risk violation
- Broker ambiguity
- Execution inconsistency
- Negative capital

### SOFT FAIL
- No signal
- Missing indicator
- Data delay

Silent failures forbidden.

---

## 12. Determinism Contract

| Mode | Deterministic |
|----|--------------|
| BACKTEST | ✅ Absolute |
| PAPER | ✅ Yes |
| LIVE | ❌ Market-driven |

Execution is the only non-deterministic layer in LIVE.

---

## 13. End-to-End Test Requirements

Mandatory assertions:

✔ Same backtest run → identical results  
✔ Risk rejection blocks execution  
✔ Strategy never places orders  
✔ Execution never changes quantity  
✔ Kill-switch halts system immediately  

---

## 14. Forbidden Anti-Patterns

❌ Strategy calling execution  
❌ Hardcoded quantities  
❌ Mode-specific engine logic  
❌ Orchestrator fixing engine bugs  
❌ Skipping engines for speed  

---

## 15. Final Codex Prompt

```
You are a senior Python engineer.

Implement the End-to-End System Orchestrator exactly as specified.
Do not add trading, risk, or strategy logic.
Enforce strict execution order and contracts.
Write full integration tests.

This code must be safe for backtest, paper, and live trading.
```

---

## Status
**Document State:** FROZEN
