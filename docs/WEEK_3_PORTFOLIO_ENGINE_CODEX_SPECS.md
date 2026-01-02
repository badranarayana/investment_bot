# ✅ WEEK 3 — PORTFOLIO ENGINE (FINAL CODEX SPECS)

---

## 1. Objective (Week-3 Deliverable)

By the end of Week-3, the system must have:

- A **Portfolio Engine** that:
  - Tracks all open positions
  - Controls total exposure & capital usage
  - Enforces portfolio-level safety rules
- Fully deterministic behavior
- Full unit-test coverage

This engine answers:

> “Can the portfolio safely hold this position right now?”

---

## 2. Scope (Strict)

### The Portfolio Engine:
- Operates **after Risk + Position engines**
- Enforces **portfolio-wide constraints**
- Determines **risk state** (NORMAL / CAUTION / RISK_OFF)

### The Portfolio Engine does NOT:
- Generate signals
- Size positions
- Modify stops
- Place orders

---

## 3. Folder Structure (FIXED)

```
core/portfolio/
├── __init__.py
├── config.py
├── models.py
├── portfolio_manager.py
├── exposure_manager.py
└── tests/
    ├── test_portfolio_manager.py
    └── test_exposure_manager.py
```

---

## 4. Configuration (`config.py`)

```yaml
max_positions: 10
max_capital_usage_pct: 0.80

max_exposure_per_symbol: 0.20
max_exposure_per_sector: 0.40

drawdown_levels:
  normal: 0.00
  caution: 0.05
  risk_off: 0.10

risk_state_position_multiplier:
  normal: 1.0
  caution: 0.5
  risk_off: 0.0
```

Rules:
- Loaded once at startup
- Immutable during runtime
- Invalid config → exception

---

## 5. Core Concepts

### Capital Usage
```
capital_used = Σ (quantity × avg_entry_price)
```

### Exposure
```
symbol_exposure_pct = position_value / total_capital
sector_exposure_pct = Σ symbol_exposures_in_sector
```

### Drawdown
```
drawdown = (equity_peak - equity) / equity_peak
```

---

## 6. Data Models (`models.py`)

### PositionSnapshot
```
symbol: str
sector: str
quantity: int
avg_entry_price: float
current_price: float
```

### PortfolioState
```
capital: float
equity: float
equity_peak: float
positions: List[PositionSnapshot]
```

### PortfolioDecision
```
allowed: bool
reason: str
risk_state: NORMAL | CAUTION | RISK_OFF
```

---

## 7. Portfolio Rules (`portfolio_manager.py`)

### Rule 1 — Max Positions
Reject new positions if:
```
len(positions) ≥ max_positions
```

---

### Rule 2 — Capital Usage Cap
Reject if:
```
(capital_used + new_position_value) >
(capital × max_capital_usage_pct)
```

---

### Rule 3 — Drawdown-Based Risk State

| Drawdown | Risk State |
|--------|-----------|
| < 5% | NORMAL |
| 5–10% | CAUTION |
| ≥ 10% | RISK_OFF |

---

### Rule 4 — Risk State Enforcement
- NORMAL → allow new positions
- CAUTION → allow, but downstream engines reduce size
- RISK_OFF → reject all new positions

---

## 8. Exposure Rules (`exposure_manager.py`)

### Rule 5 — Symbol Exposure Cap
Reject if:
```
(symbol_exposure_pct + new_position_pct)
> max_exposure_per_symbol
```

---

### Rule 6 — Sector Exposure Cap
Reject if:
```
(sector_exposure_pct + new_position_pct)
> max_exposure_per_sector
```

---

## 9. Determinism Rules
- No randomness
- No time-based logic
- Same inputs → same outputs

---

## 10. Error Handling
- Invalid capital/equity → Exception
- Missing sector → Reject
- Division by zero → Exception

---

## 11. Required Public API

### portfolio_manager.py
```
evaluate_portfolio_state(
    portfolio_state,
    new_position_value
) -> PortfolioDecision
```

### exposure_manager.py
```
check_symbol_exposure(
    portfolio_state,
    symbol,
    new_position_value
) -> bool

check_sector_exposure(
    portfolio_state,
    sector,
    new_position_value
) -> bool
```

---

## 12. Unit Tests (MANDATORY)

### Portfolio Manager
- Allow under max positions
- Reject exceeding max positions
- Drawdown state transitions
- Reject in RISK_OFF state

### Exposure Manager
- Symbol exposure breach
- Sector exposure breach
- Valid exposure pass

Framework: **pytest**

---

## 13. Explicit Prohibitions

❌ Strategy logic  
❌ Risk calculation  
❌ Position sizing  
❌ Indicator usage  
❌ Execution logic  

This engine enforces **portfolio safety only**.

---

## 14. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Portfolio Engine exactly as specified.
Do not add features or assumptions.
Write full pytest unit tests.

This code must be deterministic and safe for live trading systems.
```

---

## Status
**Document State:** FROZEN
