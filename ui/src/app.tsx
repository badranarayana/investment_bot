import { useCallback, useMemo } from "react";
import { getJson } from "./api/client";
import { usePolling } from "./api/hooks";
import { MetricCard } from "./components/MetricCard";
import { OrdersTable } from "./components/OrdersTable";
import { Panel } from "./components/Panel";
import { PositionsTable } from "./components/PositionsTable";
import { SignalsTable } from "./components/SignalsTable";
import { TrancheList } from "./components/TrancheList";
import {
  Order,
  PortfolioSnapshot,
  Position,
  RiskSnapshot,
  Signal,
  Tranche,
} from "./types";

const REFRESH_MS = 5000;

export default function App() {
  const fetchSignals = useCallback(
    () => getJson<Signal[]>("/signals?limit=50"),
    []
  );
  const fetchPositions = useCallback(
    () => getJson<Position[]>("/positions"),
    []
  );
  const fetchOrders = useCallback(
    () => getJson<Order[]>("/orders?limit=50"),
    []
  );
  const fetchTranches = useCallback(
    () => getJson<Tranche[]>("/tranches?limit=20"),
    []
  );
  const fetchRisk = useCallback(
    () => getJson<RiskSnapshot>("/risk"),
    []
  );
  const fetchPortfolio = useCallback(
    () => getJson<PortfolioSnapshot>("/portfolio"),
    []
  );

  const signals = usePolling<Signal[]>(fetchSignals, REFRESH_MS, []);
  const positions = usePolling<Position[]>(fetchPositions, REFRESH_MS, []);
  const orders = usePolling<Order[]>(fetchOrders, REFRESH_MS, []);
  const tranches = usePolling<Tranche[]>(fetchTranches, REFRESH_MS, []);
  const risk = usePolling<RiskSnapshot>(
    fetchRisk,
    REFRESH_MS,
    {
      risk_per_trade: 0,
      max_open_risk: 0,
      max_risk_per_symbol: 0,
      latest_decisions: [],
    }
  );
  const portfolio = usePolling<PortfolioSnapshot>(
    fetchPortfolio,
    REFRESH_MS,
    { risk_state: null, decisions: [] }
  );

  const statusLine = useMemo(() => {
    const parts = [];
    if (risk.error || portfolio.error) {
      parts.push("API error");
    }
    if (signals.isLoading || positions.isLoading) {
      parts.push("Refreshing");
    }
    if (parts.length === 0) {
      parts.push("Live");
    }
    return parts.join(" · ");
  }, [risk.error, portfolio.error, signals.isLoading, positions.isLoading]);

  return (
    <div className="app">
      <header className="hero">
        <div>
          <p className="hero__eyebrow">Investment Bot</p>
          <h1>Signal + Tranche Command Deck</h1>
          <p className="hero__sub">
            Periodic refresh view of signals, positions, and tranche adds.
          </p>
        </div>
        <div className="hero__status">
          <span className="status-dot" />
          <span>{statusLine}</span>
        </div>
      </header>

      <section className="metrics">
        <MetricCard
          label="Risk State"
          value={portfolio.data.risk_state ?? "UNKNOWN"}
          hint="Portfolio guardrail"
        />
        <MetricCard
          label="Risk / Trade"
          value={`${(risk.data.risk_per_trade * 100).toFixed(2)}%`}
          hint="Config"
        />
        <MetricCard
          label="Max Open Risk"
          value={`${(risk.data.max_open_risk * 100).toFixed(2)}%`}
          hint="Config"
        />
        <MetricCard
          label="Max Risk / Symbol"
          value={`${(risk.data.max_risk_per_symbol * 100).toFixed(2)}%`}
          hint="Config"
        />
      </section>

      <main className="grid">
        <Panel title="Signals" subtitle="Latest strategy outputs">
          <SignalsTable signals={signals.data} />
        </Panel>
        <Panel title="Positions" subtitle="Open positions (latest snapshot)">
          <PositionsTable positions={positions.data} />
        </Panel>
        <Panel title="Tranches" subtitle="Detected tranche signals">
          <TrancheList tranches={tranches.data} />
        </Panel>
        <Panel title="Orders" subtitle="Recent execution orders">
          <OrdersTable orders={orders.data} />
        </Panel>
      </main>
    </div>
  );
}
