# investment_bot
automatic signaling ,risk management and order management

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



backend server:
python -m uvicorn dashboard_api.app:app --app-dir src --reload

fronend server:
cd ui
npm install
npm run dev
