export type Signal = {
  symbol: string;
  direction: string;
  entry_zone: number[];
  invalidation_price: number;
  confidence: string;
  timestamp: string;
  tags: string[];
  strategy_name: string;
  portfolio_id?: string;
};

export type Position = {
  symbol: string;
  sector: string;
  direction: string;
  entry_price: number;
  stop_price: number;
  max_quantity: number;
  initial_quantity: number;
  timestamp: string;
  status: string;
  portfolio_id?: string;
};

export type Order = {
  symbol: string;
  side: string;
  order_type: string;
  price: number | null;
  quantity: number;
  tag: string;
  timestamp: string;
  portfolio_id?: string;
};

export type Tranche = {
  symbol: string;
  tranche_number: number;
  entry_zone: number[];
  stop_price: number;
  timestamp: string;
  strategy_name: string;
  portfolio_id?: string;
};

export type RiskSnapshot = {
  risk_per_trade: number;
  max_open_risk: number;
  max_risk_per_symbol: number;
  latest_decisions: Record<string, unknown>[];
};

export type PortfolioSnapshot = {
  risk_state: string | null;
  decisions: Record<string, unknown>[];
};

export type PortfolioOption = {
  id: string;
  name: string;
};

export type BrokerCredentials = {
  api_key: string;
  secret: string;
  token: string;
};

export type PortfolioCreate = {
  name: string;
  amount: number;
  broker: BrokerCredentials;
};

export type PortfolioDetail = {
  id: string;
  name: string;
  amount: number;
  broker: BrokerCredentials;
  created_at: string;
};

export type BacktestRequest = {
  strategy: string;
  symbol?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  timeframe?: string | null;
  data_source?: string | null;
  capital: number;
  portfolio_id?: string | null;
};

export type BacktestMetrics = {
  total_return_pct: number;
  cagr_pct: number;
  max_drawdown_pct: number;
  win_rate_pct: number;
  trades: number;
  avg_hold_days: number;
};

export type BacktestPoint = {
  timestamp: string;
  equity: number;
  drawdown_pct: number;
};

export type BacktestResult = {
  request: BacktestRequest;
  metrics: BacktestMetrics;
  equity_curve: BacktestPoint[];
};
