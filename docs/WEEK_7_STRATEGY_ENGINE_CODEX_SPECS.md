# ✅ WEEK 7 — STRATEGY ENGINE (FINAL CODEX SPECS)

---

## 1. Objective (Week-7 Deliverable)

By the end of Week-7, the system must have:

- A **Strategy Engine** that:
  - Defines how strategies plug into the system
  - Produces **signals only**
  - Is fully decoupled from risk, sizing, portfolio, and execution
- Fully deterministic behavior
- Full unit-test coverage

This engine answers:

> “Is there a valid trading opportunity right now?”

---

## 2. Scope (Strict)

### This engine:
- Consumes market candles and indicator outputs
- Produces standardized Signal objects

### This engine does NOT:
- Size positions
- Approve risk
- Manage trades
- Place orders
- Modify stops after entry

---

## 3. Folder Structure (FIXED)

```
strategies/
├── __init__.py
├── base_strategy.py
├── signal.py
├── strategy_engine.py
├── registry.py
├── implementations/
│   ├── __init__.py
│   ├── breakout_strategy.py
│   ├── pullback_strategy.py
│   └── trend_strategy.py
└── tests/
    ├── test_base_strategy.py
    ├── test_signal.py
    ├── test_strategy_engine.py
```

---

## 4. Core Design Rules

### Rule 1 — Signal-Only Responsibility
Strategies must never:
- Calculate position size
- Calculate capital usage
- Place orders
- Modify stops

---

### Rule 2 — Stateless Strategies
- No internal state
- No memory of past signals
- Same inputs → same outputs

---

## 5. Signal Contract (`signal.py`)

### Signal
```
symbol: str
direction: LONG | SHORT
entry_zone: Tuple[float, float]
invalidation_price: float
confidence: LOW | MEDIUM | HIGH
timestamp: datetime
tags: List[str]
strategy_name: str
```

Rules:
- Entry must be a zone
- Invalidation price mandatory
- Confidence is informational only

---

## 6. Base Strategy Interface (`base_strategy.py`)

```
class BaseStrategy(ABC):

    name: str

    def generate_signals(
        self,
        candles,
        indicators
    ) -> List[Signal]
```

Rules:
- Return empty list if no signal
- Raise exception on invalid input

---

## 7. Strategy Engine (`strategy_engine.py`)

Responsibilities:
- Load enabled strategies
- Execute independently
- Aggregate signals deterministically

API:
```
run_strategies(
    candles,
    indicators,
    enabled_strategies: List[str]
) -> List[Signal]
```

---

## 8. Strategy Registry (`registry.py`)

Responsibilities:
- Register strategies
- Enforce unique names

API:
```
register_strategy(strategy_class)
get_registered_strategies() -> Dict[str, StrategyClass]
```

---

## 9. Strategy Implementation Rules

- One strategy per file
- Uses Indicator Engine outputs
- Emits pure signals only

No risk logic allowed.

---

## 10. Determinism Rules
- No randomness
- No time shortcuts
- Same inputs → same outputs

---

## 11. Error Handling
- Invalid candles → Exception
- Missing indicators → Exception
- No signals → empty list

---

## 12. Unit Tests (MANDATORY)

- Signal validation
- Strategy correctness
- Aggregation behavior
- Registry behavior

Framework: **pytest**

---

## 13. Explicit Prohibitions

❌ Risk logic  
❌ Position sizing  
❌ Trade lifecycle logic  
❌ Execution logic  

This engine **detects opportunities only**.

---

## 14. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Strategy Engine exactly as specified.
Strategies must be stateless and signal-only.
Write full pytest unit tests.

This engine must be safe for live trading systems.
```

---

## Status
**Document State:** FROZEN
