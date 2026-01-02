# ✅ WEEK 1 — RISK ENGINE (FINAL CODEX SPECS)

## 1. Objective
By the end of Week 1, the system must have a **standalone, deterministic Risk Engine**.

The Risk Engine is the **gatekeeper of capital** and must operate independently of:
- Market data
- Indicators
- Strategies
- Execution logic

---

## 2. Scope
The Risk Engine answers only one question:

> “Is this trade allowed, and if yes, what is the maximum safe quantity?”

---

## 3. Folder Structure (Fixed)

```
core/risk/
├── __init__.py
├── config.py
├── models.py
├── risk_manager.py
└── tests/
    └── test_risk_manager.py
```

---

## 4. Configuration (`config.py`)

```yaml
risk_per_trade: 0.01
max_open_risk: 0.06
max_risk_per_symbol: 0.02
max_open_trades: 10
lot_size: 1
```

Rules:
- Loaded once at startup
- Immutable during runtime
- Missing values → hard failure

---

## 5. Data Models (`models.py`)

### TradeRequest
```
symbol: str
direction: LONG | SHORT
entry_price: float
stop_price: float
```

### OpenPosition
```
symbol: str
quantity: int
entry_price: float
stop_price: float
```

### PortfolioState
```
capital: float
open_positions: List[OpenPosition]
```

### RiskDecision
```
approved: bool
reason: str
quantity: int
risk_amount: float
stop_distance: float
portfolio_risk_pct_after: float
symbol_risk_pct_after: float
```

---

## 6. Core Calculations

```
stop_distance = abs(entry_price - stop_price)
risk_amount = capital × risk_per_trade
quantity = floor(risk_amount / stop_distance)
```

---

## 7. Validation Rules

1. **Price Validation**
   - Reject if entry_price ≤ 0
   - Reject if stop_price ≤ 0
   - Reject if entry_price == stop_price

2. **Quantity Validation**
   - quantity ≥ 1
   - quantity × stop_distance ≤ risk_amount

3. **Trade Count Limit**
   ```
   len(open_positions) < max_open_trades
   ```

4. **Symbol Risk Cap**
   ```
   (symbol_open_risk + new_trade_risk) ≤ capital × max_risk_per_symbol
   ```

5. **Portfolio Risk Cap**
   ```
   (total_open_risk + new_trade_risk) ≤ capital × max_open_risk
   ```

---

## 8. Determinism Rules
- No randomness
- No timestamps
- No external state
- Same inputs → same outputs

---

## 9. Error Handling
- Invalid inputs → Exception
- Risk rejection → approved=False with reason
- No silent corrections

---

## 10. Required Public API (`risk_manager.py`)

```
calculate_stop_distance(entry_price, stop_price)
calculate_position_size(capital, risk_per_trade, stop_distance, lot_size)
calculate_open_risk(open_positions)
evaluate_trade(trade_request, portfolio_state, risk_config) -> RiskDecision
```

---

## 11. Unit Tests (Mandatory)

Must include tests for:
- Valid trade approval
- Missing/invalid stop
- Zero or negative prices
- Symbol risk breach
- Portfolio risk breach
- Trade count breach
- Quantity rounding edge case
- Empty portfolio

Framework: **pytest**

---

## 12. Explicit Prohibitions

❌ Indicators  
❌ ATR / volatility logic  
❌ Trailing stops  
❌ Strategy confidence weighting  
❌ Dynamic risk adjustment  

This engine enforces risk — it does not make trading decisions.

---

## 13. Final Codex Prompt

```
You are a senior Python engineer.

Implement a deterministic Risk Engine exactly as specified.
Do not add features or assumptions.
Raise exceptions instead of guessing.
Write full pytest unit tests.

This code must be safe for live trading systems.
```

---

## Status
**Document State:** FROZEN
