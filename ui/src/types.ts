export type Signal = {
  symbol: string;
  direction: string;
  entry_zone: number[];
  invalidation_price: number;
  confidence: string;
  timestamp: string;
  tags: string[];
  strategy_name: string;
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
};

export type Order = {
  symbol: string;
  side: string;
  order_type: string;
  price: number | null;
  quantity: number;
  tag: string;
  timestamp: string;
};

export type Tranche = {
  symbol: string;
  tranche_number: number;
  entry_zone: number[];
  stop_price: number;
  timestamp: string;
  strategy_name: string;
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
