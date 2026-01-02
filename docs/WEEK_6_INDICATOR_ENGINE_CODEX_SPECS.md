# ✅ WEEK 6 — INDICATOR ENGINE (FINAL CODEX SPECS)

---

## 1. Objective (Week-6 Deliverable)

By the end of Week-6, the system must have:

- An **Indicator Engine** that:
  - Computes technical indicators deterministically
  - Is reusable across strategies
  - Supports optional caching
- Fully unit-tested
- Zero dependency on strategies, risk, portfolio, or execution logic

This engine answers:

> “Given clean price data, what are the correct indicator values?”

---

## 2. Scope (Strict)

### This engine:
- Computes indicators only
- Accepts validated OHLC candles as input
- Returns indicator values in standard structures

### This engine does NOT:
- Generate signals
- Decide trades
- Adjust parameters dynamically
- Fetch market data

---

## 3. Folder Structure (FIXED)

```
data/indicators/
├── __init__.py
├── config.py
├── indicator_engine.py
├── indicators/
│   ├── atr.py
│   ├── adx.py
│   ├── rsi.py
│   ├── psar.py
│   └── moving_average.py
└── tests/
    ├── test_indicator_engine.py
    ├── test_atr.py
    ├── test_adx.py
    ├── test_rsi.py
    ├── test_psar.py
    └── test_moving_average.py
```

---

## 4. Configuration (`config.py`)

```yaml
default_periods:
  atr: 14
  adx: 14
  rsi: 14
  sma: 20
  ema: 20

cache_enabled: true
cache_max_size: 500
```

Rules:
- Defaults only — strategies may override explicitly
- Config loaded once
- Immutable at runtime

---

## 5. Input Contract

### Indicator Input
```
candles: List[Candle]
```

Rules:
- Candles must be time-ordered
- No missing bars
- Validated by Market Data Engine

---

## 6. Output Contract

### Indicator Output
```
{
  "indicator_name": List[float | None]
}
```

Rules:
- Output length equals input length
- Insufficient lookback → None
- No NaN values allowed

---

## 7. Indicator Implementations

### ATR (`atr.py`)
- Wilder’s smoothing
- Deterministic

API:
```
compute_atr(candles, period=None) -> List[float | None]
```

---

### ADX (`adx.py`)
- +DI, -DI, ADX
- Wilder smoothing

API:
```
compute_adx(candles, period=None)
-> { "adx": [...], "plus_di": [...], "minus_di": [...] }
```

---

### RSI (`rsi.py`)
- Standard RSI
- Output range 0–100

API:
```
compute_rsi(candles, period=None) -> List[float | None]
```

---

### PSAR (`psar.py`)
- Deterministic Parabolic SAR

API:
```
compute_psar(candles, af=0.02, max_af=0.2) -> List[float]
```

---

### Moving Averages (`moving_average.py`)
- SMA
- EMA

API:
```
compute_sma(candles, period)
compute_ema(candles, period)
```

---

## 8. Indicator Engine (`indicator_engine.py`)

Responsibilities:
- Dispatch indicator calculations
- Handle caching
- Validate inputs

API:
```
get_indicator(candles, indicator_name, params={}) -> Dict[str, List]
```

---

## 9. Caching Rules

- Cache key must include indicator name + parameters
- Cache must be bounded (LRU)
- Cache optional via config

---

## 10. Determinism Rules
- No randomness
- No timestamps
- Same inputs → same outputs

---

## 11. Error Handling
- Invalid indicator name → Exception
- Invalid parameters → Exception
- Insufficient candles → None-filled output

---

## 12. Unit Tests (MANDATORY)

- Correct output length
- Deterministic results
- Cache correctness
- Parameter override behavior

Framework: **pytest**

---

## 13. Explicit Prohibitions

❌ Signal generation  
❌ Strategy logic  
❌ Risk logic  
❌ Market data fetching  

This engine **calculates only**.

---

## 14. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Indicator Engine exactly as specified.
Do not add features or indicators.
Write full pytest unit tests.

This engine must be deterministic and safe for backtesting and live systems.
```

---

## Status
**Document State:** FROZEN
