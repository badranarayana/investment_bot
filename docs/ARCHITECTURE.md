# 🏗️ ARCHITECTURE.md
**Trading System — Structural Design & Data Flow**

---

## 1. Purpose of This Document
This document defines the **structural architecture** of the trading system.

It specifies:
- Engine boundaries
- Data flow
- Dependency rules
- Allowed and forbidden interactions

If code violates this architecture, it must be refactored.

---

## 2. High-Level System Overview

```
Market Data
     ↓
Indicator Engine
     ↓
Strategy Engine
     ↓
Risk Engine
     ↓
Position / Tranche Engine
     ↓
Portfolio Engine
     ↓
Trade Lifecycle Engine
     ↓
Execution Engine
     ↓
Reporting & Monitoring
```

Data flows downward only. Circular dependencies are forbidden.

---

## 3. Core Design Principles

### 3.1 Single Responsibility
Each engine has exactly one responsibility.

### 3.2 Dependency Direction
Higher-level logic depends on lower-level utilities — never the reverse.

### 3.3 Deterministic Core
Risk, Position, Portfolio, and Backtesting engines must be deterministic.

---

## 4. Engine Responsibilities

### 4.1 Market Data Engine
- Provides clean OHLCV data
- Handles corporate actions
- Normalizes timeframes

Forbidden: indicators, signals, risk logic

---

### 4.2 Indicator Engine
- Computes indicators (ATR, ADX, RSI)
- Caches results

Forbidden: signals, strategies, risk rules

---

### 4.3 Strategy Engine
- Detects opportunities
- Generates signals only

Forbidden: sizing, risk, capital allocation

---

### 4.4 Risk Engine
- Validates trades
- Enforces risk limits

Forbidden: market data, indicators, strategy logic

---

### 4.5 Position / Tranche Engine
- Converts risk into quantity
- Manages tranches

Forbidden: signals, portfolio exposure logic

---

### 4.6 Portfolio Engine
- Manages all open positions
- Controls exposure and capital

Forbidden: indicators, strategies, execution

---

### 4.7 Trade Lifecycle Engine
- Manages trades post-entry
- Updates stops and exits

Forbidden: entry decisions, risk overrides

---

### 4.8 Backtesting Engine
- Simulates historical execution
- Produces equity curves and drawdowns

Forbidden: live execution, optimization in prod

---

### 4.9 Execution Engine
- Places and manages orders
- Interfaces with brokers

Forbidden: risk overrides, strategy decisions

---

### 4.10 Reporting & Monitoring
- Metrics, dashboards, alerts, logs

---

## 5. Data Flow Rules

Allowed:
Data → Indicator → Strategy → Risk → Position → Portfolio → Trade → Execution

Forbidden:
- Execution → Strategy
- Strategy → Risk config
- Portfolio → Risk override

---

## 6. Configuration Architecture
- YAML/JSON only
- Loaded at startup
- Immutable during runtime

---

## 7. Fail-Safe Design
- Invalid input → reject
- Data inconsistency → halt
- Execution failure → alert and stop

---

## 8. Testing Architecture
Unit tests mandatory for:
- Risk
- Position sizing
- Portfolio exposure

---

## 9. Anti-Patterns
❌ Circular dependencies  
❌ Strategy-specific risk rules  
❌ Hidden global state  

---

## 10. Guiding Principle
**Structure protects discipline. Discipline protects capital.**

---

## Status
Document State: FROZEN
