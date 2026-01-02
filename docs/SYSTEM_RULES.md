# 📘 SYSTEM_RULES.md
**Trading System — Non-Negotiable Rules**

---

## 1. Purpose of This Document
This document defines the **immutable rules** governing the design, implementation, and operation of the trading system.

If any code, strategy, or feature **violates these rules**, it is considered **invalid**, regardless of profitability.

This document has **higher authority than code**.

---

## 2. Core Philosophy

### 2.1 Risk-First Principle
- Capital preservation is the primary objective.
- Profit is a by-product of controlled risk.
- No trade is allowed without predefined risk.

> “The system exists to survive adverse conditions.”

---

### 2.2 Determinism Over Prediction
- The system does not attempt to predict markets.
- Decisions must be deterministic given the same inputs.
- Randomness is prohibited except in explicitly isolated simulation modules.

---

### 2.3 Modularity & Separation of Concerns
Each engine has **one responsibility**.
No engine may assume responsibilities of another.

Violation of boundaries is considered a system defect.

---

## 3. Engine Responsibilities (Strict Boundaries)

### 3.1 Strategy Engine
**Allowed**
- Detect opportunities
- Generate signals

**Prohibited**
- Position sizing
- Risk calculation
- Capital allocation
- Trade management

---

### 3.2 Risk Engine
**Allowed**
- Enforce risk limits
- Validate trades
- Calculate position size

**Prohibited**
- Market data access
- Strategy logic
- Stop modification
- Optimization

---

### 3.3 Position / Tranche Engine
**Allowed**
- Convert approved risk into quantities
- Manage tranche rules

**Prohibited**
- Signal generation
- Stop loss calculation
- Portfolio exposure logic

---

### 3.4 Portfolio Engine
**Allowed**
- Manage multiple positions
- Control exposure & correlations
- Enforce portfolio-level constraints

**Prohibited**
- Indicator calculations
- Entry logic
- Strategy decisions

---

### 3.5 Trade Lifecycle Engine
**Allowed**
- Manage open positions
- Update stops according to predefined rules
- Handle partial exits

**Prohibited**
- Entry logic
- Risk overrides
- Strategy decisions

---

### 3.6 Backtesting Engine
**Allowed**
- Simulate historical execution
- Measure performance & drawdowns

**Prohibited**
- Parameter optimization inside production code
- Live execution logic

---

### 3.7 Execution Engine
**Allowed**
- Place, modify, cancel orders
- Enforce stops and targets
- Record executions

**Prohibited**
- Risk rule modification
- Strategy overrides

---

## 4. Risk Rules (Non-Negotiable)

### 4.1 Mandatory Stop Loss
- Every trade must have a stop loss at entry.
- Trades without a valid stop are rejected.

---

### 4.2 Fixed Risk Budget
- Risk per trade is capped.
- Portfolio open risk is capped.
- Risk limits are defined in configuration files only.

No runtime modification is allowed.

---

### 4.3 No Risk Escalation
- Total risk must never increase after entry.
- Additional tranches must be funded entirely by unrealized profit.

---

### 4.4 Drawdown Protection
- System must track portfolio drawdown.
- Risk must reduce automatically as drawdown increases.

---

## 5. Capital Management Rules
- Capital is a shared, finite resource.
- Capital usage must be explicitly tracked.
- Cash availability must be validated before every trade.

Margin assumptions must be explicit and conservative.

---

## 6. Determinism & Reproducibility
- Same inputs → same outputs
- No hidden state
- No time-dependent logic
- All randomness must be seeded and isolated

Backtests must be reproducible.

---

## 7. Configuration Rules
- All parameters live in config files.
- No hard-coded thresholds.
- Config changes require versioning.

Code must not silently fall back to defaults.

---

## 8. Error Handling Policy
- Fail fast on invalid inputs
- Explicit error messages
- No silent corrections

If the system is uncertain, it must **not trade**.

---

## 9. Logging & Auditability
- Every trade decision must be logged.
- Risk rejections must include reason.
- Logs must be human-readable.

The system must be auditable after the fact.

---

## 10. Testing Requirements
- Unit tests are mandatory for:
  - Risk calculations
  - Position sizing
  - Portfolio exposure
- No feature is complete without tests.

Test failure = feature failure.

---

## 11. Live Trading Safety Rules
- Paper trading must precede live trading.
- Live execution requires manual enablement.
- Emergency stop must be available.

---

## 12. Change Management
- Any change to risk logic requires:
  - Documentation update
  - Test update
  - Explicit approval

Profitability alone does not justify changes.

---

## 13. Prohibited Practices
❌ Overfitting  
❌ Curve fitting  
❌ Hidden overrides  
❌ Strategy-specific risk exceptions  
❌ Runtime parameter tuning  

---

## 14. Guiding Principle (Final)
> **“The system must survive even when the strategy fails.”**

---

## Status
- **Document State:** FROZEN  
- **Modification Policy:** Explicit, documented changes only
