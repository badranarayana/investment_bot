# ✅ WEEK 5 — MARKET DATA ENGINE (FINAL CODEX SPECS)

---

## 1. Objective (Week-5 Deliverable)

By the end of Week-5, the system must have:

- A **Market Data Engine** that:
  - Stores and serves OHLCV data
  - Handles multiple timeframes
  - Handles corporate actions safely
  - Validates data integrity
- Fully deterministic behavior
- Full unit-test coverage

This engine answers:

> “What is the correct, clean price data at this time?”

---

## 2. Scope (Strict)

### This engine:
- Provides **read-only market data**
- Normalizes timeframes
- Validates price integrity
- Applies corporate actions safely

### This engine does NOT:
- Generate indicators
- Generate signals
- Apply risk logic
- Decide trades

---

## 3. Folder Structure (FIXED)

```
data/market/
├── __init__.py
├── models.py
├── ohlc_store.py
├── resampler.py
├── corporate_actions.py
├── data_validator.py
└── tests/
    ├── test_ohlc_store.py
    ├── test_resampler.py
    ├── test_corporate_actions.py
    └── test_data_validator.py
```

---

## 4. Core Data Model (`models.py`)

### Candle
```
symbol: str
timestamp: datetime (timezone-aware)
open: float
high: float
low: float
close: float
volume: float
timeframe: DAILY | WEEKLY | MONTHLY | INTRADAY
```

Rules:
- Candle is immutable
- No missing fields allowed

---

## 5. OHLC Store (`ohlc_store.py`)

### Responsibilities
- Append-only OHLC storage
- Serve data by symbol, timeframe, and date range

### Required API
```
get_ohlc(symbol, timeframe, start_date, end_date) -> List[Candle]
```

Rules:
- No overwrites
- Missing data → exception

---

## 6. Resampler (`resampler.py`)

### Responsibilities
- Convert lower timeframe to higher timeframe

### Resampling Rules
- Open → first candle open
- High → max high
- Low → min low
- Close → last candle close
- Volume → sum

### Required API
```
resample(candles, target_timeframe) -> List[Candle]
```

---

## 7. Corporate Actions (`corporate_actions.py`)

### Supported Actions
- Stock splits
- Bonus issues
- Dividends (price-adjusted)

### Rules
- Raw data must remain unchanged
- Adjusted data must be reproducible

### Required API
```
apply_corporate_actions(candles, actions) -> List[Candle]
```

---

## 8. Data Validation (`data_validator.py`)

### Validation Rules
Reject if:
- open > high
- low > high
- close not in [low, high]
- negative volume
- duplicate timestamps

### Required API
```
validate_candles(candles) -> None
```

---

## 9. Determinism Rules
- No randomness
- No current-time dependency
- Same inputs → same outputs

---

## 10. Error Handling
- Corrupt data → Exception
- Missing data → Exception
- Invalid timeframe → Exception

---

## 11. Unit Tests (MANDATORY)

### Must Test
- OHLC retrieval
- Resampling correctness
- Corporate action adjustments
- Data validation failures

Framework: **pytest**

---

## 12. Explicit Prohibitions

❌ Indicators  
❌ Strategy logic  
❌ Risk logic  
❌ Execution logic  

This engine provides **price truth only**.

---

## 13. Final Codex Prompt

```
You are a senior Python engineer.

Implement the Market Data Engine exactly as specified.
Do not add features or assumptions.
Do not mutate raw data.
Write full pytest unit tests.

This engine must be safe for backtesting and live trading.
```

---

## Status
**Document State:** FROZEN
