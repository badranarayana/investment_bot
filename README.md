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
set ZERODHA_API_KEY=wa209ze5f9l80m2b
set ZERODHA_ACCESS_TOKEN=BtfQ2RS2tS5N7sIfQI1ucTDuunrFKRo9 

python -m uvicorn dashboard_api.app:app --app-dir src --reload

fronend server:
cd ui
npm install
npm run dev

---------
py -3.12 -m venv venv312
venv312\Scripts\activate
pip install -r requirements.txt
set PYTHONPATH=d:\investment_bot\src
set INVESTMENT_BOT_DB_CREATE_ALL=1
python -c "from database import DatabaseSeeder, get_engine, get_session_factory; s=get_session_factory(get_engine())(); DatabaseSeeder().seed(s); s.close()"
-------------------------------------
python -c "from database import DatabaseSeeder, get_engine, get_session_factory, Base; e=get_engine(); Base.metadata.create_all(e); s=get_session_factory(e)(); DatabaseSeeder().seed(s); s.close()"



