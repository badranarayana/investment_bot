# ✅ WEEK 4 — TRADE LIFECYCLE ENGINE (FINAL CODEX SPECS)
## (Updated: Optional Partial Exits)

---

## 1. Objective (Week-4 Deliverable)

By the end of Week-4, the system must have:

- A **Trade Lifecycle Engine** that:
  - Manages trades after entry
  - Updates stops deterministically
  - Handles **optional** partial exits
  - Enforces break-even and trailing logic
- Fully deterministic behavior
- Full unit-test coverage

This engine answers:

> “Given price movement, how should an existing trade be managed?”

---

## 2. Scope (Strict)

### This engine:
- Operates **only after a trade is open**
- Receives trade state and latest price as inputs
- Produces trade updates (stop / exit decisions)

### This engine does NOT:
- Decide entries
- Approve risk
- Size positions
- Place orders
- Fetch market data

---

## 3. Folder Structure (FIXED)

```
core/trade/
├── __init__.py
├── config.py
├── models.py
├── trade_state_machine.py
├── stop_manager.py
├── exit_manager.py
└── tests/
    ├── test_trade_state_machine.py
    ├── test_stop_manager.py
    └── test_exit_manager.py
```

---

## 4. Configuration (`config.py`)

```yaml
move_stop_to_break_even_at_r: 1.0

enable_partial_exits: true

partial_exit_rules:
  - r_multiple: 2.0
    exit_pct: 0.25
  - r_multiple: 3.0
    exit_pct: 0.25

max_partial_exits: 2

allow_trailing_stop: true
```

Rules:
- Config loaded once
- Immutable during runtime
- If `enable_partial_exits = false`, partial exit rules must be ignored
- Invalid config → exception

---

## 5. Core Concepts

### R-Multiple
```
R = (current_price - entry_price) / initial_stop_distance
```

### Trade States
```
OPEN → PARTIAL → TRAILING → CLOSED
```

If partial exits are disabled:
```
OPEN → TRAILING → CLOSED
```

---

## 6. Data Models (`models.py`)

### Trade
```
symbol: str
direction: LONG | SHORT
entry_price: float
initial_stop_price: float
current_stop_price: float
quantity: int
remaining_quantity: int
realized_pnl: float
state: OPEN | PARTIAL | TRAILING | CLOSED
partial_exit_count: int
```

### TradeUpdate
```
action: NONE | UPDATE_STOP | PARTIAL_EXIT | FULL_EXIT
new_stop_price: float | None
exit_quantity: int | None
reason: str
```

---

## 7. Trade State Machine (`trade_state_machine.py`)

### Rule 1 — Valid States
Only:
```
OPEN, PARTIAL, TRAILING, CLOSED
```

Invalid state → Exception.

---

### Rule 2 — State Transitions

With partial exits enabled:
```
OPEN → PARTIAL
PARTIAL → TRAILING
TRAILING → CLOSED
OPEN → CLOSED (stop hit)
```

With partial exits disabled:
```
OPEN → TRAILING
TRAILING → CLOSED
OPEN → CLOSED (stop hit)
```

No backward transitions.

---

## 8. Stop Management Rules (`stop_manager.py`)

### Rule 3 — Break-Even Stop
When:
```
R ≥ move_stop_to_break_even_at_r
```

Then:
```
current_stop_price = entry_price
```

Applied once only.

---

### Rule 4 — Trailing Stop Activation

- If partial exits enabled:
  - Trailing allowed only after first partial exit
- If partial exits disabled:
  - Trailing allowed after break-even

---

### Rule 5 — Trailing Stop Update
- Stop must never move backward
- Trailing logic must be passed as a function input
- Engine must remain strategy-agnostic

---

## 9. Exit Rules (`exit_manager.py`)

### Rule 6 — Optional Partial Exits
Partial exits are evaluated **only if**:
```
enable_partial_exits == true
```

And:
```
R ≥ r_multiple
partial_exit_count < max_partial_exits
```

Exit quantity:
```
exit_quantity = floor(quantity × exit_pct)
exit_quantity ≥ 1
```

---

### Rule 7 — Full Exit
Trade must fully exit if:
- Price hits current stop
- Remaining quantity ≤ 0

---

## 10. Determinism Rules
- No randomness
- No time-based logic
- Same inputs → same outputs

---

## 11. Error Handling
- Invalid prices → Exception
- Stop moving backward → Exception
- Exit quantity rounding to zero → Reject exit

---

## 12. Required Public API

### trade_state_machine.py
```
evaluate_trade_state(trade, current_price) -> TradeUpdate
```

### stop_manager.py
```
update_stop(trade, current_price, trailing_logic_fn=None) -> TradeUpdate
```

### exit_manager.py
```
evaluate_exits(trade, current_price) -> TradeUpdate
```

---

## 13. Unit Tests (MANDATORY)

✔ Partial exits enabled → partial exit triggered  
✔ Partial exits disabled → no partial exits  
✔ OPEN → TRAILING when partial exits disabled  
✔ Break-even stop update  
✔ Trailing stop never moves backward  
✔ Full exit at stop  

Framework: **pytest**

---

## 14. Explicit Prohibitions

❌ Strategy logic  
❌ Risk overrides  
❌ Position resizing  
❌ Indicator usage  
❌ Order placement  

This engine enforces **post-entry discipline only**.

---

## 15. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Trade Lifecycle Engine exactly as specified.
Partial exits must be optional and fully controlled by configuration.
Do not add features or assumptions.
Write full pytest unit tests.

This engine must enforce post-entry discipline strictly.
```

---

## Status
**Document State:** FROZEN
