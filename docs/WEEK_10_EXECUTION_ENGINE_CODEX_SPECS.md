# ✅ WEEK 10 — EXECUTION ENGINE (FINAL CODEX SPECS)
## (Paper Trading + Live Trading)

---

## 1. Objective (Week-10 Deliverable)

By the end of Week-10, the system must have:

- A **unified Execution Engine** supporting:
  - Paper trading
  - Live trading
- Strict separation from strategy, risk, and portfolio logic
- Full auditability
- Safe failure handling

This engine answers:

> “How are orders placed, tracked, and reconciled safely?”

---

## 2. Core Philosophy (NON-NEGOTIABLE)

Execution must:

- Follow instructions exactly
- Be stateless with respect to strategy
- Be auditable and fail-safe

Execution must NEVER:

❌ Decide whether to trade  
❌ Resize positions  
❌ Modify stops or targets  
❌ Override broker responses  

---

## 3. Supported Modes

### PAPER Mode
- Deterministic simulated fills
- Used for dry runs and forward testing

### LIVE Mode
- Real broker interaction
- Non-deterministic fills
- Requires confirmations

---

## 4. Folder Structure (FIXED)

```
execution/
├── __init__.py
├── config.py
├── execution_engine.py
├── order_manager.py
├── adapters/
│   ├── base_adapter.py
│   ├── paper_adapter.py
│   └── live_adapter.py
├── models.py
├── audit_log.py
└── tests/
    ├── test_execution_engine.py
    ├── test_order_manager.py
    ├── test_paper_adapter.py
```

---

## 5. Configuration (`config.py`)

```yaml
mode: PAPER | LIVE

order_timeout_seconds: 30
max_retries: 2

paper:
  slippage_pct: 0.001
  commission_pct: 0.0003

live:
  require_exchange_ack: true
  require_fill_confirmation: true
```

---

## 6. Data Models (`models.py`)

### ExecutionOrder
```
symbol: str
side: BUY | SELL
order_type: MARKET | LIMIT | SL | SL-M
price: float | None
quantity: int
tag: str
timestamp: datetime
```

### ExecutionResult
```
order_id: str
status: PENDING | FILLED | PARTIAL | REJECTED | CANCELLED
filled_quantity: int
avg_fill_price: float | None
message: str
timestamp: datetime
```

---

## 7. Execution Engine (`execution_engine.py`)

API:
```
submit_order(order: ExecutionOrder) -> ExecutionResult
cancel_order(order_id: str) -> ExecutionResult
```

Responsibilities:
- Route orders to adapter
- Track lifecycle
- Return execution results

---

## 8. Order Manager (`order_manager.py`)

Responsibilities:
- Track pending orders
- Enforce timeouts
- Prevent duplicate orders (by tag)
- Handle retries safely

---

## 9. Adapter Interface (`base_adapter.py`)

```
class BaseExecutionAdapter(ABC):
    def place_order(order: ExecutionOrder) -> ExecutionResult
    def cancel_order(order_id: str) -> ExecutionResult
```

---

## 10. Paper Adapter (`paper_adapter.py`)

- Immediate simulated fills
- Deterministic slippage and commission
- Never fails silently

---

## 11. Live Adapter (`live_adapter.py`)

- Sends orders to broker
- Waits for acknowledgements
- Handles partial fills
- Rejects ambiguous broker states

---

## 12. Audit Log (`audit_log.py`)

- Append-only
- Logs submissions, fills, cancels, errors
- Timestamped and immutable

---

## 13. Determinism Rules

| Mode | Deterministic |
|----|-------------|
| PAPER | ✅ Yes |
| LIVE | ❌ No |

---

## 14. Error Handling

- Network error → retry
- Broker rejection → hard fail
- Timeout → cancel
- Inconsistent state → halt trading

---

## 15. Unit Tests (MANDATORY)

- Paper order fills
- Slippage & commission correctness
- Duplicate prevention
- Timeout handling

Framework: **pytest**

---

## 16. Explicit Prohibitions

❌ Risk logic  
❌ Strategy logic  
❌ Position sizing  
❌ Portfolio access  

Execution obeys instructions only.

---

## 17. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Execution Engine exactly as specified.
Support paper and live modes using adapters.
Write full pytest unit tests.

This engine must be safe for real capital deployment.
```

---

## Status
**Document State:** FROZEN
