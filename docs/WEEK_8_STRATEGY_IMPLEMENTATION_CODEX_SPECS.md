# ✅ WEEK 8 — STRATEGY IMPLEMENTATION ENGINE (FINAL CODEX SPECS)

---

## 1. Objective (Week-8 Deliverable)

By the end of Week-8, the system must have:

- Production-ready **strategy implementations**
- Strictly **signal-only logic**
- Compatibility with Market Data, Indicator, and Strategy Engines
- Fully deterministic behavior
- Full unit-test coverage

This layer answers:

> “Under precisely what conditions should a trading signal be emitted?”

---

## 2. Global Non-Negotiable Rules

All strategies MUST:

- Be stateless
- Use only candles + Indicator Engine outputs
- Emit standardized `Signal` objects
- Define explicit invalidation logic
- Be deterministic

They MUST NEVER:

❌ Size positions  
❌ Modify or calculate stops  
❌ Access portfolio, risk, or trade engines  
❌ Place orders  

---

## 3. Strategy Set (LOCKED)

1. Breakout Strategy  
2. Pullback Strategy  
3. Trend Continuation (HH/HL) Strategy  

No additional strategies allowed in Week-8.

---

## 4. Common Filters (Reusable)

### ADX Strength
```
ADX ≥ 25
```

### Volume Expansion
```
current_volume ≥ 1.5 × SMA(volume, 20)
```

### RSI Regime
- Bullish: RSI ∈ [40, 70]
- Bearish: RSI ∈ [30, 60]

### Market Structure
- LONG: Higher High + Higher Low
- SHORT: Lower Low + Lower High

---

## 5. Breakout Strategy

### LONG Conditions
1. Close > max(high of last N candles)
2. ADX ≥ 25
3. Volume expansion
4. Candle close confirmation

### Entry Zone
```
(resistance, resistance × 1.01)
```

### Invalidation
```
resistance × 0.99
```

Tags: `["breakout", "momentum", "volatility"]`

---

## 6. Pullback Strategy

### Trend Qualification
- ADX ≥ 25
- Price above EMA(20) or EMA(50)
- HH / HL structure

### Pullback (any one)
- Retrace to EMA(20) or EMA(50)
- RSI 40–50
- Fibonacci 38.2%–61.8%

### Entry Zone
```
(pullback_low, pullback_high)
```

### Invalidation
```
last_swing_low
```

Tags: `["pullback", "trend", "continuation"]`

---

## 7. Trend Continuation Strategy

### Conditions
- HH → HL → HH
- ADX ≥ 30
- RSI ≥ 50
- Price above EMA(50)

### Entry Zone
```
(recent_high, recent_high × 1.005)
```

### Invalidation
```
last_higher_low
```

Tags: `["trend", "hh_hl", "continuation"]`

---

## 8. Confidence Assignment

| Confidence | Meaning |
|----------|--------|
| HIGH | All filters + strong volume |
| MEDIUM | Core conditions |
| LOW | Borderline ADX/volume |

Confidence is informational only.

---

## 9. Signal Emission Rules

- Max 1 signal per symbol per strategy per candle
- Duplicate key:
```
(symbol, strategy_name, timestamp)
```

---

## 10. Determinism Rules

- No randomness
- No current-time usage
- Same inputs → same outputs

---

## 11. Error Handling

- Missing indicators → Exception
- Insufficient candles → empty list
- Invalid structure → no signal

---

## 12. Unit Tests (MANDATORY)

- Signal emission on valid setup
- No signal when rules fail
- Correct entry zone & invalidation
- Deterministic repeatability

Framework: **pytest**

---

## 13. Explicit Prohibitions

❌ Stop logic  
❌ Position sizing  
❌ Risk logic  
❌ Execution logic  

---

## 14. Final Codex Prompt

```
You are a senior Python engineer.

Implement Week 8 strategies exactly as specified.
Emit signals only.
Do not add risk, sizing, or execution logic.
Write full pytest unit tests.
```

---

## Status
**Document State:** FROZEN
