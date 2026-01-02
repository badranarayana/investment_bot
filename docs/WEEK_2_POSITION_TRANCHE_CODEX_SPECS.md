# ✅ WEEK 2 — POSITION SIZING & TRANCHE ENGINE (FINAL CODEX SPECS)
## (Updated: Unrealized-Profit-Covered Risk)

---

## 1. Objective (Week-2 Deliverable)

By the end of Week-2, the system must have:

- A **Position Sizing Engine** that converts approved risk → quantity
- A **Tranche Engine** that supports pyramiding
- A strict rule that **new tranche risk must be fully covered by existing unrealized profit**
- Fully deterministic behavior
- Full unit-test coverage

This engine answers:

> “How much can I add now without increasing worst-case risk?”

---

## 2. Scope (Strict)

### This engine:
- Operates **after Risk Engine approval**
- Uses **risk-approved max quantity**
- Ensures **worst-case loss never increases**
- Manages **tranche sequencing only**

### This engine does NOT:
- Decide stops
- Decide entries
- Manage portfolio exposure
- Access indicators or market data feeds

---

## 3. Folder Structure (FIXED)

```
core/position/
├── __init__.py
├── config.py
├── models.py
├── position_sizer.py
├── tranche_manager.py
└── tests/
    ├── test_position_sizer.py
    └── test_tranche_manager.py
```

---

## 4. Configuration (`config.py`)

```yaml
initial_tranche_pct: 0.40
max_tranches: 4

tranche_sequence:
  - 0.40
  - 0.25
  - 0.20
  - 0.15

break_even_after_tranche: 3
```

Rules:
- Sum of tranche_sequence = 1.0
- Config loaded once
- Immutable during runtime
- Invalid config → exception

---

## 5. Core Concepts

### Planned Position
The **maximum quantity approved by the Risk Engine**, split into tranches.

### Unrealized Profit
```
unrealized_profit =
    (current_price - avg_entry_price) × total_quantity
```

### New Tranche Risk
```
new_tranche_risk =
    new_tranche_quantity × stop_distance
```

---

## 6. Data Models (`models.py`)

### PositionPlan
```
symbol: str
max_quantity: int
tranche_sequence: List[float]
```

### TrancheState
```
tranche_number: int
quantity: int
entry_price: float
```

### PositionState
```
symbol: str
total_quantity: int
avg_entry_price: float
open_tranches: List[TrancheState]
```

### TrancheDecision
```
allowed: bool
reason: str
quantity: int
tranche_number: int
```

---

## 7. Position Sizing Rules (`position_sizer.py`)

### Rule 1 — Risk Engine Ceiling
```
Σ tranche_quantities ≤ max_quantity
```

---

### Rule 2 — Initial Tranche
```
initial_quantity = floor(max_quantity × initial_tranche_pct)
```

- Must be ≥ 1
- Must respect lot size
- If < 1 → reject entire position

---

### Rule 3 — Tranche Quantities
For tranche `n`:
```
tranche_quantity = floor(max_quantity × tranche_sequence[n])
```

---

## 8. Tranche Rules (`tranche_manager.py`)

### Rule 4 — Sequential Tranches
- Tranches must be added in order
- No skipping tranche numbers

---

### Rule 5 — Unrealized-Profit-Covered Risk (CRITICAL)

For any tranche `n > 1`:

```
existing_unrealized_profit =
    (current_price - avg_entry_price) × total_quantity
```

```
new_tranche_risk =
    tranche_quantity × stop_distance
```

✅ **Allow tranche only if:**
```
existing_unrealized_profit ≥ new_tranche_risk
```

Otherwise:
```
allowed = False
reason = "Insufficient unrealized profit to cover additional risk"
```

This guarantees **worst-case risk never increases**.

---

### Rule 6 — Break-Even Constraint
After tranche number ≥ `break_even_after_tranche`:

- Position must be net profitable
- Avg entry price ≤ current price (LONG)

Else → reject tranche.

---

### Rule 7 — Max Tranches
Reject if:
```
current_tranches ≥ max_tranches
```

---

## 9. Determinism Rules
- No randomness
- No hidden state
- Same inputs → same outputs
- `current_price` must be explicitly passed

---

## 10. Error Handling
- Invalid inputs → Exception
- Quantity rounding to zero → Reject tranche
- Missing position state → Reject tranche

No silent fixes.

---

## 11. Required Public API

### position_sizer.py
```
build_position_plan(
    symbol,
    max_quantity,
    tranche_sequence
) -> PositionPlan
```

### tranche_manager.py
```
can_add_tranche(
    position_plan,
    position_state,
    current_price,
    stop_distance
) -> TrancheDecision
```

---

## 12. Unit Tests (MANDATORY)

### Position Sizer
- Initial quantity correctness
- Tranche sum equals max quantity
- Rounding edge cases

### Tranche Manager
- First tranche allowed
- Reject tranche without sufficient unrealized profit
- Allow tranche when profit covers risk
- Reject exceeding max tranches
- Reject tranche after break-even violation

Framework: **pytest**

---

## 13. Explicit Prohibitions

❌ Indicators  
❌ ATR / volatility logic  
❌ Stop modification  
❌ Portfolio exposure logic  
❌ Strategy confidence weighting  

This engine manages **quantity and risk neutrality only**.

---

## 14. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Position Sizing and Tranche Engine exactly as specified.
Ensure that new tranche risk is fully covered by existing unrealized profit.
Do not add features or assumptions.
Write full pytest unit tests.

This code must be deterministic and safe for live trading systems.
```

---

## Status
**Document State:** FROZEN
