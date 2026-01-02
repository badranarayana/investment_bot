┌────────────────────┐
│  Market Data Engine │
└─────────┬──────────┘
          ↓
┌────────────────────┐
│ Indicator Engine   │
└─────────┬──────────┘
          ↓
┌────────────────────┐
│ Strategy Engine    │  → Signal
└─────────┬──────────┘
          ↓
┌────────────────────┐
│ Risk Engine        │  → RiskDecision
└─────────┬──────────┘
          ↓
┌──────────────────────────┐
│ Position & Tranche Engine│ → PositionDecision
└─────────┬────────────────┘
          ↓
┌────────────────────┐
│ Portfolio Engine   │  → ApprovedTrade
└─────────┬──────────┘
          ↓
┌────────────────────┐
│ Trade Lifecycle    │  → ExecutionOrder
└─────────┬──────────┘
          ↓
┌────────────────────┐
│ Execution Engine   │  → ExecutionResult
└─────────┬──────────┘
          ↓
┌────────────────────┐
│ State / Logs       │
└────────────────────┘
