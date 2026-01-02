# ✅ GLOBAL SYSTEM INTEGRATION SPEC
## (Applies to ALL Engines — NON-NEGOTIABLE)

---

## 1. Purpose of This Spec

This document defines:

- How **all engines interact**
- Execution **order & data flow**
- What engines are **allowed / forbidden** to do
- How **backtest, paper, and live** modes share the same logic

This answers:

> “How does the whole system work together without breaking discipline?”

---

## 2. Engine Inventory (AUTHORITATIVE)

| Order | Engine | Responsibility |
|----|------|----------------|
| 1 | Market Data Engine | Truth of price |
| 2 | Indicator Engine | Deterministic calculations |
| 3 | Strategy Engine | Signal generation |
| 4 | Risk Engine | Capital approval |
| 5 | Position & Tranche Engine | Quantity calculation |
| 6 | Portfolio Engine | Exposure & drawdown control |
| 7 | Trade Lifecycle Engine | Stop & exit management |
| 8 | Execution Engine | Order placement |
| 9 | Backtesting Engine | Historical replay |
| 10 | Reporting Engine | Observability (optional) |

⚠️ No engine may skip or reorder this chain.

---

## 3. Global Execution Flow (LIVE & PAPER)

```
Market Data
   ↓
Indicator Engine
   ↓
Strategy Engine
   ↓
Risk Engine
   ↓
Position & Tranche Engine
   ↓
Portfolio Engine
   ↓
Trade Lifecycle Engine
   ↓
Execution Engine
   ↓
State Persistence
```

Each engine:
- Receives immutable input
- Returns explicit output
- Never mutates upstream state

---

## 4. Engine Communication Rules

### Rule 1 — No Direct Cross-Talk
Forbidden:
- Strategy → Execution
- Strategy → Portfolio
- Execution → Risk

All communication flows **forward only**.

---

### Rule 2 — Immutable Inputs
Engines must treat inputs as **read-only**.  
If mutation is required, create a **new object**.

---

### Rule 3 — Explicit Contracts Only
Engines communicate only via defined models:
- Signal
- RiskDecision
- PositionDecision
- TradeUpdate
- ExecutionOrder
- ExecutionResult

No shared globals.

---

## 5. Engine Responsibility Firewall

| Engine | MAY DO | MUST NOT DO |
|-----|-------|------------|
| Strategy | Emit signals | Size, stop, execute |
| Risk | Approve capital | Generate signals |
| Position | Calculate quantity | Approve trades |
| Portfolio | Enforce limits | Place orders |
| Lifecycle | Update stops | Enter trades |
| Execution | Place orders | Think |

---

## 6. Mode Control (CRITICAL)

### Supported Modes
```
BACKTEST
PAPER
LIVE
```

- Mode selected once at startup
- Immutable during runtime

### Mode Behavior Matrix

| Engine | Backtest | Paper | Live |
|-----|--------|-------|------|
| Market Data | Historical | Live feed | Live feed |
| Execution | Simulator | Paper adapter | Zerodha adapter |
| Reporting | Historical | Optional | Optional |

⚠️ Strategy, Risk, Position logic must be identical across modes.

---

## 7. State Ownership Rules

| State | Owner |
|----|-----|
| Price data | Market Data Engine |
| Indicators | Indicator Engine |
| Signals | Strategy Engine |
| Risk state | Risk Engine |
| Positions | Portfolio Engine |
| Trades | Trade Lifecycle Engine |
| Orders | Execution Engine |

No shared ownership.

---

## 8. Error Propagation Policy

### Hard Fail (Stop Trading)
- Risk violation
- Execution inconsistency
- Broker ambiguity
- Negative capital

### Soft Fail (Skip Cycle)
- Missing indicators
- No signal
- Data delay

No silent failures.

---

## 9. Determinism Contract

| Mode | Deterministic |
|----|-------------|
| Backtest | ✅ Absolute |
| Paper | ✅ Yes |
| Live | ❌ Market-dependent |

Deterministic engines:
- Strategy
- Risk
- Position
- Portfolio
- Lifecycle

Execution is the only non-deterministic layer in LIVE mode.

---

## 10. Persistence & Audit (MINIMUM)

Every cycle must persist:
- Signals
- Risk decisions
- Orders
- Execution results
- Trade state updates

Persistence is append-only.

---

## 11. Kill-Switch Rules (MANDATORY)

Trading must HALT if:
- Portfolio drawdown exceeds max
- Broker state inconsistent
- Risk Engine throws hard exception
- Manual kill-switch triggered

Kill-switch overrides all engines.

---

## 12. Forbidden Anti-Patterns

❌ Strategy-specific execution hacks  
❌ Risk overrides  
❌ Mode-specific logic inside strategies  
❌ Hidden indicator state  

Violation invalidates the system.

---

## 13. Final System Contract

> Alpha is free to explore.  
> Risk is not negotiable.  
> Execution is obedient.  
> Reporting is honest.

---

## Status
**Document State:** FROZEN
