# ✅ ZERODHA EXECUTION ADAPTER CODEX SPECS
## (Paper + Live | Kite Connect Integration)

---

## 1. Objective

Implement a **Zerodha-specific execution adapter** that:

- Integrates with **Zerodha Kite Connect**
- Supports **Paper** and **Live** execution
- Plugs into the existing **Execution Engine**
- Preserves strict safety, auditability, and failure handling

This adapter answers:

> “How do ExecutionOrders get translated into safe Zerodha orders?”

---

## 2. Architectural Placement (NON-NEGOTIABLE)

Zerodha logic must exist **only here**:

```
execution/adapters/zerodha_adapter.py
```

❌ No Zerodha imports outside this adapter.

---

## 3. Dependencies

Allowed:
- `kiteconnect` (official SDK)
- Python standard library

Forbidden:
❌ Raw REST calls  
❌ Strategy / risk / portfolio imports  

---

## 4. Authentication Model

### Credentials (Injected at Startup)
```
api_key
api_secret
access_token
```

Rules:
- Access token generated outside runtime
- Adapter validates session on startup
- Expired/invalid token → hard failure

---

## 5. Supported Order Types

| Internal Order | Zerodha Order |
|--------------|---------------|
| MARKET | MARKET |
| LIMIT | LIMIT |
| SL | SL |
| SL-M | SL-M |

Unsupported orders → immediate rejection.

---

## 6. Adapter Class Definition

```
class ZerodhaExecutionAdapter(BaseExecutionAdapter):
```

---

## 7. place_order(order)

### Steps
1. Validate ExecutionOrder
2. Map to Zerodha order format
3. Call `kite.place_order`
4. Capture `order_id`
5. Return `ExecutionResult(status=PENDING)`

---

## 8. cancel_order(order_id)

### Steps
1. Call `kite.cancel_order`
2. Confirm cancellation
3. Return ExecutionResult

---

## 9. Order Status Tracking

Zerodha is asynchronous.

Adapter must poll:
```
kite.order_history(order_id)
```

Track transitions:
- OPEN → COMPLETE
- OPEN → PARTIAL
- OPEN → CANCELLED
- OPEN → REJECTED

No assumptions allowed.

---

## 10. Fill Handling

### COMPLETE
```
filled_quantity = sum(fill.qty)
avg_price = VWAP of fills
```

### PARTIAL
- Emit PARTIAL ExecutionResult
- Order remains active

---

## 11. Failure Handling (STRICT)

| Scenario | Action |
|-------|--------|
| Network error | Retry (bounded) |
| Order rejected | HARD FAIL |
| Unknown state | HALT trading |
| Quantity mismatch | HALT trading |

Fail **safe**, not aggressive.

---

## 12. Audit Logging (MANDATORY)

Log:
- Request payload
- Broker response
- Status transitions
- Errors

Logs are append-only.

---

## 13. Paper Mode (Zerodha-Compatible)

Paper mode must:
- Use same adapter interface
- Simulate Zerodha order IDs
- Simulate realistic fills:
  - Market → next candle open
  - SL → trigger-based

Paper behavior must mirror live as closely as possible.

---

## 14. Determinism Rules

| Mode | Deterministic |
|----|-------------|
| Paper | ✅ Yes |
| Live | ❌ No |

Paper mode must match backtest logic.

---

## 15. Unit Tests (MANDATORY)

✔ Order mapping correctness  
✔ Unsupported order rejection  
✔ Status transition handling  
✔ Partial fill handling  

All Kite calls must be **mocked**.

Framework: **pytest**

---

## 16. Explicit Prohibitions

❌ Infinite retries  
❌ Silent failures  
❌ Risk overrides  
❌ Strategy imports  

Execution must be obedient and auditable.

---

## 17. Final Codex Prompt

```
You are a senior Python engineer.

Implement a Zerodha Execution Adapter using Kite Connect.
Integrate it with the existing Execution Engine.
Do not add trading, risk, or sizing logic.
Handle broker responses strictly.
Write full pytest unit tests with mocked SDK calls.

This adapter must be safe for real capital trading.
```

---

## Status
**Document State:** FROZEN
