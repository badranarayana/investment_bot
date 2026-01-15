import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { getJson, postJson } from "./api/client";
import { usePolling } from "./api/hooks";
import { MetricCard } from "./components/MetricCard";
import { OrdersTable } from "./components/OrdersTable";
import { Panel } from "./components/Panel";
import { PositionsTable } from "./components/PositionsTable";
import { SignalsTable } from "./components/SignalsTable";
import { TrancheList } from "./components/TrancheList";
import {
  BacktestRequest,
  BacktestResult,
  Order,
  PortfolioCreate,
  PortfolioDetail,
  PortfolioOption,
  PortfolioSnapshot,
  Position,
  RiskSnapshot,
  Signal,
  Tranche,
} from "./types";

// 5000
const REFRESH_MS = 100000;
type ChartPoint = {
  x: number;
  y: number;
  value: number;
};

type ChartPointData = ChartPoint & {
  timestamp: string;
  drawdown_pct: number;
};

type LineSeries = {
  width: number;
  height: number;
  padding: number;
  points: string;
  minValue: number;
  maxValue: number;
  pointList: ChartPoint[];
};

const buildLineSeries = (
  values: number[],
  width: number,
  height: number,
  padding: number
): LineSeries | null => {
  if (values.length === 0) {
    return null;
  }
  const minValue = Math.min(...values);
  const maxValue = Math.max(...values);
  const range = maxValue - minValue || 1;
  const pointList = values.map((value, index) => {
    const x =
      padding + (index / Math.max(1, values.length - 1)) * (width - padding * 2);
    const y = padding + (1 - (value - minValue) / range) * (height - padding * 2);
    return { x, y, value };
  });
  return {
    width,
    height,
    padding,
    points: pointList.map((point) => `${point.x},${point.y}`).join(" "),
    minValue,
    maxValue,
    pointList,
  };
};

const TABS = [
  "overview",
  "signals",
  "positions",
  "tranches",
  "orders",
  "backtest",
  "portfolio",
] as const;
type TabKey = (typeof TABS)[number];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>("overview");
  const [positionStatus, setPositionStatus] = useState("ALL");
  const [positionDirection, setPositionDirection] = useState("ALL");
  const [positionSearch, setPositionSearch] = useState("");
  const [positionPage, setPositionPage] = useState(1);
  const [positionPageSize, setPositionPageSize] = useState(10);
  const [selectedSymbol, setSelectedSymbol] = useState<string | null>(null);
  const [trancheModalOpen, setTrancheModalOpen] = useState(false);
  const [signalDirection, setSignalDirection] = useState("ALL");
  const [signalStrategy, setSignalStrategy] = useState("ALL");
  const [signalSearch, setSignalSearch] = useState("");
  const [signalPage, setSignalPage] = useState(1);
  const [signalPageSize, setSignalPageSize] = useState(10);
  const [orderSide, setOrderSide] = useState("ALL");
  const [orderType, setOrderType] = useState("ALL");
  const [orderSearch, setOrderSearch] = useState("");
  const [orderPage, setOrderPage] = useState(1);
  const [orderPageSize, setOrderPageSize] = useState(10);
  const [portfolioId, setPortfolioId] = useState<string | null>(null);
  const [portfolioNameInput, setPortfolioNameInput] = useState("");
  const [portfolioAmountInput, setPortfolioAmountInput] = useState("");
  const [portfolioApiKeyInput, setPortfolioApiKeyInput] = useState("");
  const [portfolioSecretInput, setPortfolioSecretInput] = useState("");
  const [portfolioTokenInput, setPortfolioTokenInput] = useState("");
  const [portfolioSubmitError, setPortfolioSubmitError] = useState<string | null>(
    null
  );
  const [portfolioSubmitStatus, setPortfolioSubmitStatus] = useState<
    string | null
  >(null);
  const [portfolioSubmitting, setPortfolioSubmitting] = useState(false);
  const [createdPortfolio, setCreatedPortfolio] =
    useState<PortfolioDetail | null>(null);
  const [backtestStrategy, setBacktestStrategy] = useState("trend");
  const [backtestSymbol, setBacktestSymbol] = useState("");
  const [backtestStart, setBacktestStart] = useState("");
  const [backtestEnd, setBacktestEnd] = useState("");
  const [backtestTimeframe, setBacktestTimeframe] = useState("DAILY");
  const [backtestDataSource, setBacktestDataSource] =
    useState("synthetic");
  const [backtestCapital, setBacktestCapital] = useState("100000");
  const [backtestResult, setBacktestResult] =
    useState<BacktestResult | null>(null);
  const [backtestError, setBacktestError] = useState<string | null>(null);
  const [backtestSubmitting, setBacktestSubmitting] = useState(false);
  const [backtestShowTable, setBacktestShowTable] = useState(false);
  const [backtestHover, setBacktestHover] = useState<ChartPointData | null>(
    null
  );
  const fetchPortfolios = useCallback(
    () => getJson<PortfolioOption[]>("/portfolios"),
    []
  );
  const fetchPortfolioDetails = useCallback(
    () => getJson<PortfolioDetail[]>("/portfolio-details"),
    []
  );
  const fetchSignals = useCallback(() => {
    const params = new URLSearchParams({ limit: "50" });
    if (portfolioId) {
      params.set("portfolio_id", portfolioId);
    }
    return getJson<Signal[]>(`/signals?${params.toString()}`);
  }, [portfolioId]);
  const fetchPositions = useCallback(() => {
    const params = new URLSearchParams();
    if (portfolioId) {
      params.set("portfolio_id", portfolioId);
    }
    const query = params.toString();
    return getJson<Position[]>(`/positions${query ? `?${query}` : ""}`);
  }, [portfolioId]);
  const fetchOrders = useCallback(() => {
    const params = new URLSearchParams({ limit: "50" });
    if (portfolioId) {
      params.set("portfolio_id", portfolioId);
    }
    return getJson<Order[]>(`/orders?${params.toString()}`);
  }, [portfolioId]);
  const fetchTranches = useCallback(() => {
    const params = new URLSearchParams({ limit: "20" });
    if (portfolioId) {
      params.set("portfolio_id", portfolioId);
    }
    if (selectedSymbol) {
      params.set("symbol", selectedSymbol);
    }
    return getJson<Tranche[]>(`/tranches?${params.toString()}`);
  }, [portfolioId, selectedSymbol]);
  const fetchRisk = useCallback(() => {
    const params = new URLSearchParams();
    if (portfolioId) {
      params.set("portfolio_id", portfolioId);
    }
    const query = params.toString();
    return getJson<RiskSnapshot>(`/risk${query ? `?${query}` : ""}`);
  }, [portfolioId]);
  const fetchPortfolio = useCallback(() => {
    const params = new URLSearchParams();
    if (portfolioId) {
      params.set("portfolio_id", portfolioId);
    }
    const query = params.toString();
    return getJson<PortfolioSnapshot>(`/portfolio${query ? `?${query}` : ""}`);
  }, [portfolioId]);

  const signals = usePolling<Signal[]>(fetchSignals, REFRESH_MS, []);
  const positions = usePolling<Position[]>(fetchPositions, REFRESH_MS, []);
  const orders = usePolling<Order[]>(fetchOrders, REFRESH_MS, []);
  const tranches = usePolling<Tranche[]>(fetchTranches, REFRESH_MS, []);
  const portfolios = usePolling<PortfolioOption[]>(fetchPortfolios, REFRESH_MS, []);
  const portfolioDetails = usePolling<PortfolioDetail[]>(
    fetchPortfolioDetails,
    REFRESH_MS,
    []
  );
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
    if (
      risk.error ||
      portfolio.error ||
      portfolioDetails.error ||
      backtestError
    ) {
      parts.push("API error");
    }
    if (signals.isLoading || positions.isLoading) {
      parts.push("Refreshing");
    }
    if (parts.length === 0) {
      parts.push("Live");
    }
    return parts.join(" - ");
  }, [
    risk.error,
    portfolio.error,
    portfolioDetails.error,
    backtestError,
    signals.isLoading,
    positions.isLoading,
  ]);

  const positionStatusOptions = useMemo(() => {
    const statuses = new Set<string>();
    positions.data.forEach((position) => {
      if (position.status) {
        statuses.add(position.status);
      }
    });
    const values = Array.from(statuses).sort();
    return ["ALL", ...values];
  }, [positions.data]);

  const positionDirectionOptions = useMemo(() => {
    const directions = new Set<string>();
    positions.data.forEach((position) => {
      if (position.direction) {
        directions.add(position.direction);
      }
    });
    const values = Array.from(directions).sort();
    return ["ALL", ...values];
  }, [positions.data]);

  const filteredPositions = useMemo(() => {
    let filtered = positions.data;
    if (positionStatus !== "ALL") {
      filtered = filtered.filter(
        (position) => position.status === positionStatus
      );
    }
    if (positionDirection !== "ALL") {
      filtered = filtered.filter(
        (position) => position.direction === positionDirection
      );
    }
    if (positionSearch.trim()) {
      const needle = positionSearch.trim().toUpperCase();
      filtered = filtered.filter((position) =>
        position.symbol.toUpperCase().includes(needle)
      );
    }
    return filtered;
  }, [positionDirection, positionSearch, positionStatus, positions.data]);

  const signalDirectionOptions = useMemo(() => {
    const directions = new Set<string>();
    signals.data.forEach((signal) => {
      if (signal.direction) {
        directions.add(signal.direction);
      }
    });
    const values = Array.from(directions).sort();
    return ["ALL", ...values];
  }, [signals.data]);

  const signalStrategyOptions = useMemo(() => {
    const strategies = new Set<string>();
    signals.data.forEach((signal) => {
      if (signal.strategy_name) {
        strategies.add(signal.strategy_name);
      }
    });
    const values = Array.from(strategies).sort();
    return ["ALL", ...values];
  }, [signals.data]);

  const filteredSignals = useMemo(() => {
    let filtered = signals.data;
    if (signalDirection !== "ALL") {
      filtered = filtered.filter(
        (signal) => signal.direction === signalDirection
      );
    }
    if (signalStrategy !== "ALL") {
      filtered = filtered.filter(
        (signal) => signal.strategy_name === signalStrategy
      );
    }
    if (signalSearch.trim()) {
      const needle = signalSearch.trim().toUpperCase();
      filtered = filtered.filter((signal) =>
        signal.symbol.toUpperCase().includes(needle)
      );
    }
    return filtered;
  }, [signalDirection, signalSearch, signalStrategy, signals.data]);

  const orderSideOptions = useMemo(() => {
    const sides = new Set<string>();
    orders.data.forEach((order) => {
      if (order.side) {
        sides.add(order.side);
      }
    });
    const values = Array.from(sides).sort();
    return ["ALL", ...values];
  }, [orders.data]);

  const orderTypeOptions = useMemo(() => {
    const types = new Set<string>();
    orders.data.forEach((order) => {
      if (order.order_type) {
        types.add(order.order_type);
      }
    });
    const values = Array.from(types).sort();
    return ["ALL", ...values];
  }, [orders.data]);

  const filteredOrders = useMemo(() => {
    let filtered = orders.data;
    if (orderSide !== "ALL") {
      filtered = filtered.filter((order) => order.side === orderSide);
    }
    if (orderType !== "ALL") {
      filtered = filtered.filter((order) => order.order_type === orderType);
    }
    if (orderSearch.trim()) {
      const needle = orderSearch.trim().toUpperCase();
      filtered = filtered.filter((order) =>
        order.symbol.toUpperCase().includes(needle)
      );
    }
    return filtered;
  }, [orderSearch, orderSide, orderType, orders.data]);

  const totalOrderPages = useMemo(() => {
    if (orderPageSize <= 0) {
      return 1;
    }
    return Math.max(1, Math.ceil(filteredOrders.length / orderPageSize));
  }, [filteredOrders.length, orderPageSize]);

  useEffect(() => {
    setOrderPage(1);
  }, [orderSide, orderType, orderSearch, orderPageSize, portfolioId]);

  useEffect(() => {
    if (orderPage > totalOrderPages) {
      setOrderPage(totalOrderPages);
    }
  }, [orderPage, totalOrderPages]);

  const pagedOrders = useMemo(() => {
    const start = (orderPage - 1) * orderPageSize;
    return filteredOrders.slice(start, start + orderPageSize);
  }, [filteredOrders, orderPage, orderPageSize]);

  const totalSignalPages = useMemo(() => {
    if (signalPageSize <= 0) {
      return 1;
    }
    return Math.max(1, Math.ceil(filteredSignals.length / signalPageSize));
  }, [filteredSignals.length, signalPageSize]);

  useEffect(() => {
    setSignalPage(1);
  }, [
    signalDirection,
    signalStrategy,
    signalSearch,
    signalPageSize,
    portfolioId,
  ]);

  useEffect(() => {
    if (signalPage > totalSignalPages) {
      setSignalPage(totalSignalPages);
    }
  }, [signalPage, totalSignalPages]);

  const pagedSignals = useMemo(() => {
    const start = (signalPage - 1) * signalPageSize;
    return filteredSignals.slice(start, start + signalPageSize);
  }, [filteredSignals, signalPage, signalPageSize]);

  const totalPositionPages = useMemo(() => {
    if (positionPageSize <= 0) {
      return 1;
    }
    return Math.max(1, Math.ceil(filteredPositions.length / positionPageSize));
  }, [filteredPositions.length, positionPageSize]);

  useEffect(() => {
    setPositionPage(1);
  }, [
    positionStatus,
    positionDirection,
    positionSearch,
    positionPageSize,
    portfolioId,
  ]);

  useEffect(() => {
    setSelectedSymbol(null);
    setTrancheModalOpen(false);
  }, [portfolioId]);

  useEffect(() => {
    if (positionPage > totalPositionPages) {
      setPositionPage(totalPositionPages);
    }
  }, [positionPage, totalPositionPages]);

  const pagedPositions = useMemo(() => {
    const start = (positionPage - 1) * positionPageSize;
    return filteredPositions.slice(start, start + positionPageSize);
  }, [filteredPositions, positionPage, positionPageSize]);

  const portfolioName = useMemo(() => {
    const match = portfolios.data.find((item) => item.id === portfolioId);
    return match?.name ?? "All Portfolios";
  }, [portfolioId, portfolios.data]);

  const mergedPortfolioDetails = useMemo(() => {
    if (!createdPortfolio) {
      return portfolioDetails.data;
    }
    const exists = portfolioDetails.data.some(
      (detail) => detail.id === createdPortfolio.id
    );
    if (exists) {
      return portfolioDetails.data;
    }
    return [createdPortfolio, ...portfolioDetails.data];
  }, [createdPortfolio, portfolioDetails.data]);

  const equityChart = useMemo(() => {
    if (!backtestResult) {
      return null;
    }
    const values = backtestResult.equity_curve.map((point) => point.equity);
    return buildLineSeries(values, 600, 200, 16);
  }, [backtestResult]);

  const equitySparkline = useMemo(() => {
    if (!backtestResult) {
      return null;
    }
    const values = backtestResult.equity_curve.map((point) => point.equity);
    return buildLineSeries(values, 180, 60, 6);
  }, [backtestResult]);

  const equityChartPoints = useMemo<ChartPointData[]>(() => {
    if (!equityChart || !backtestResult) {
      return [];
    }
    return equityChart.pointList.map((point, index) => {
      const dataPoint = backtestResult.equity_curve[index];
      return {
        ...point,
        timestamp: dataPoint?.timestamp ?? "",
        drawdown_pct: dataPoint?.drawdown_pct ?? 0,
      };
    });
  }, [backtestResult, equityChart]);

  const equitySegments = useMemo(() => {
    if (!equityChart || !backtestResult) {
      return null;
    }
    const baselineValue = backtestResult.request.capital;
    const range = equityChart.maxValue - equityChart.minValue || 1;
    const baselineY =
      equityChart.padding +
      (1 - (baselineValue - equityChart.minValue) / range) *
        (equityChart.height - equityChart.padding * 2);
    const aboveSegments: ChartPoint[][] = [];
    const belowSegments: ChartPoint[][] = [];
    let currentAbove: ChartPoint[] | null = null;
    let currentBelow: ChartPoint[] | null = null;
    const points = equityChart.pointList;

    const pushPoint = (
      segments: ChartPoint[][],
      current: ChartPoint[] | null,
      point: ChartPoint
    ) => {
      if (!current) {
        current = [];
        segments.push(current);
      }
      const last = current[current.length - 1];
      if (!last || last.x !== point.x || last.y !== point.y) {
        current.push(point);
      }
      return current;
    };

    for (let index = 0; index < points.length - 1; index += 1) {
      const p1 = points[index];
      const p2 = points[index + 1];
      const above1 = p1.y <= baselineY;
      const above2 = p2.y <= baselineY;
      if (above1 && above2) {
        currentBelow = null;
        currentAbove = pushPoint(aboveSegments, currentAbove, p1);
        currentAbove = pushPoint(aboveSegments, currentAbove, p2);
        continue;
      }
      if (!above1 && !above2) {
        currentAbove = null;
        currentBelow = pushPoint(belowSegments, currentBelow, p1);
        currentBelow = pushPoint(belowSegments, currentBelow, p2);
        continue;
      }
      const t = (baselineY - p1.y) / (p2.y - p1.y);
      const cross: ChartPoint = {
        x: p1.x + t * (p2.x - p1.x),
        y: baselineY,
        value: baselineValue,
      };
      if (above1) {
        currentBelow = null;
        currentAbove = pushPoint(aboveSegments, currentAbove, p1);
        currentAbove = pushPoint(aboveSegments, currentAbove, cross);
        currentAbove = null;
        currentBelow = pushPoint(belowSegments, currentBelow, cross);
        currentBelow = pushPoint(belowSegments, currentBelow, p2);
      } else {
        currentAbove = null;
        currentBelow = pushPoint(belowSegments, currentBelow, p1);
        currentBelow = pushPoint(belowSegments, currentBelow, cross);
        currentBelow = null;
        currentAbove = pushPoint(aboveSegments, currentAbove, cross);
        currentAbove = pushPoint(aboveSegments, currentAbove, p2);
      }
    }

    const buildPath = (segments: ChartPoint[][]) =>
      segments
        .map((segment) =>
          segment
            .map((point, pointIndex) =>
              `${pointIndex === 0 ? "M" : "L"} ${point.x} ${point.y}`
            )
            .join(" ")
        )
        .join(" ");

    return {
      baselineY,
      abovePath: buildPath(aboveSegments),
      belowPath: buildPath(belowSegments),
    };
  }, [backtestResult, equityChart]);

  const handleSelectSymbol = useCallback((symbol: string) => {
    setSelectedSymbol(symbol);
    setTrancheModalOpen(true);
  }, []);

  const handleCreatePortfolio = useCallback(
    async (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      const name = portfolioNameInput.trim();
      const amount = Number.parseFloat(portfolioAmountInput);
      if (!name) {
        setPortfolioSubmitError("Portfolio name is required.");
        setPortfolioSubmitStatus(null);
        return;
      }
      if (!Number.isFinite(amount) || amount <= 0) {
        setPortfolioSubmitError("Amount must be a positive number.");
        setPortfolioSubmitStatus(null);
        return;
      }
      setPortfolioSubmitting(true);
      setPortfolioSubmitError(null);
      setPortfolioSubmitStatus(null);
      try {
        const payload: PortfolioCreate = {
          name,
          amount,
          broker: {
            api_key: portfolioApiKeyInput.trim(),
            secret: portfolioSecretInput.trim(),
            token: portfolioTokenInput.trim(),
          },
        };
        const created = await postJson<PortfolioDetail, PortfolioCreate>(
          "/portfolios",
          payload
        );
        setCreatedPortfolio(created);
        setPortfolioNameInput("");
        setPortfolioAmountInput("");
        setPortfolioApiKeyInput("");
        setPortfolioSecretInput("");
        setPortfolioTokenInput("");
        setPortfolioSubmitStatus("Portfolio added.");
      } catch (err) {
        setPortfolioSubmitError(
          err instanceof Error ? err.message : "Unable to add portfolio."
        );
      } finally {
        setPortfolioSubmitting(false);
      }
    },
    [
      portfolioApiKeyInput,
      portfolioAmountInput,
      portfolioNameInput,
      portfolioSecretInput,
      portfolioTokenInput,
    ]
  );

  const handleBacktestSubmit = useCallback(
    async (event: FormEvent<HTMLFormElement>) => {
      event.preventDefault();
      const capital = Number.parseFloat(backtestCapital);
      if (!Number.isFinite(capital) || capital <= 0) {
        setBacktestError("Capital must be a positive number.");
        return;
      }
      setBacktestSubmitting(true);
      setBacktestError(null);
      try {
        const payload: BacktestRequest = {
          strategy: backtestStrategy,
          symbol: backtestSymbol.trim() || null,
          start_date: backtestStart || null,
          end_date: backtestEnd || null,
          timeframe: backtestTimeframe,
          data_source: backtestDataSource,
          capital,
          portfolio_id: portfolioId,
        };
        const result = await postJson<BacktestResult, BacktestRequest>(
          "/backtests",
          payload
        );
        setBacktestResult(result);
        setBacktestShowTable(false);
        setBacktestHover(null);
      } catch (err) {
        setBacktestError(
          err instanceof Error ? err.message : "Unable to run backtest."
        );
      } finally {
        setBacktestSubmitting(false);
      }
    },
    [
      backtestCapital,
      backtestDataSource,
      backtestEnd,
      backtestStart,
      backtestStrategy,
      backtestSymbol,
      backtestTimeframe,
      portfolioId,
    ]
  );

  const maskCredential = useCallback((value: string) => {
    if (!value) {
      return "N/A";
    }
    if (value.length <= 4) {
      return `${value[0]}***`;
    }
    return `${value.slice(0, 3)}...${value.slice(-2)}`;
  }, []);

  return (
    <div
      className={`app ${
        activeTab === "overview"
          ? "app--overview"
          : activeTab === "positions"
          ? "app--positions"
          : activeTab === "signals"
          ? "app--signals"
          : activeTab === "tranches"
          ? "app--tranches"
          : activeTab === "orders"
          ? "app--orders"
          : activeTab === "backtest"
          ? "app--backtest"
          : activeTab === "portfolio"
          ? "app--portfolio"
          : ""
      }`}
    >
      <div className="app-header">
        <div className="app-header__title">Investment Bot</div>
        <div className="app-header__center">
          <div className="app-header__badge">Operations Dashboard</div>
          <div className="app-header__controls">
            <label htmlFor="portfolio">Portfolio</label>
            <select
              id="portfolio"
              value={portfolioId ?? ""}
              onChange={(event) =>
                setPortfolioId(event.target.value || null)
              }
            >
              <option value="">All Portfolios</option>
              {portfolios.data.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
          </div>
        </div>
        <nav className="tabs app-header__tabs" aria-label="Dashboard sections">
          {TABS.map((tab) => (
            <button
              key={tab}
              type="button"
              className={`tab ${activeTab === tab ? "tab--active" : ""}`}
              onClick={() => setActiveTab(tab)}
              aria-pressed={activeTab === tab}
            >
              {tab}
            </button>
          ))}
        </nav>
      </div>
      <section className="metrics">
        <MetricCard
          label="Portfolio"
          value={portfolioName}
          hint="Selected context"
        />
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

      <main
        className={`grid ${
          activeTab === "overview" ? "grid--overview" : "grid--single"
        } ${activeTab === "positions" ? "grid--positions" : ""}`}
      >
        {(activeTab === "overview" || activeTab === "signals") && (
          <div className="grid__signals">
            <Panel
              title="Signals"
              subtitle="Latest strategy outputs"
              className={
                activeTab === "signals" ? "panel--stretch panel--wide" : undefined
              }
            >
              <div className="panel__toolbar">
                <div className="panel__field">
                  <label htmlFor="signal-direction">Direction</label>
                  <select
                    id="signal-direction"
                    value={signalDirection}
                    onChange={(event) => setSignalDirection(event.target.value)}
                  >
                    {signalDirectionOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="panel__field">
                  <label htmlFor="signal-strategy">Strategy</label>
                  <select
                    id="signal-strategy"
                    value={signalStrategy}
                    onChange={(event) => setSignalStrategy(event.target.value)}
                  >
                    {signalStrategyOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="panel__field">
                  <label htmlFor="signal-search">Symbol</label>
                  <input
                    id="signal-search"
                    type="text"
                    placeholder="Search"
                    value={signalSearch}
                    onChange={(event) => setSignalSearch(event.target.value)}
                  />
                </div>
                <div className="panel__field">
                  <label htmlFor="signal-page-size">Rows</label>
                  <select
                    id="signal-page-size"
                    value={signalPageSize}
                    onChange={(event) =>
                      setSignalPageSize(Number(event.target.value))
                    }
                  >
                    {[5, 10, 20, 50].map((size) => (
                      <option key={size} value={size}>
                        {size}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <SignalsTable signals={pagedSignals} />
              <div className="panel__footer">
                <button
                  type="button"
                  className="button"
                  onClick={() => setSignalPage((page) => Math.max(1, page - 1))}
                  disabled={signalPage <= 1}
                >
                  Prev
                </button>
                <span className="panel__page-info">
                  Page {signalPage} of {totalSignalPages}
                </span>
                <button
                  type="button"
                  className="button"
                  onClick={() =>
                    setSignalPage((page) =>
                      Math.min(totalSignalPages, page + 1)
                    )
                  }
                  disabled={signalPage >= totalSignalPages}
                >
                  Next
                </button>
              </div>
            </Panel>
          </div>
        )}
        {(activeTab === "overview" || activeTab === "positions") && (
          <div className="grid__positions">
            <Panel
              title="Positions"
              subtitle="Open positions (latest snapshot)"
              className={
                activeTab === "positions"
                  ? "panel--stretch panel--wide"
                  : undefined
              }
            >
              <div className="panel__toolbar">
                <div className="panel__field">
                  <label htmlFor="position-status">Status</label>
                  <select
                    id="position-status"
                    value={positionStatus}
                    onChange={(event) => setPositionStatus(event.target.value)}
                  >
                    {positionStatusOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="panel__field">
                  <label htmlFor="position-direction">Direction</label>
                  <select
                    id="position-direction"
                    value={positionDirection}
                    onChange={(event) => setPositionDirection(event.target.value)}
                  >
                    {positionDirectionOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="panel__field">
                  <label htmlFor="position-search">Symbol</label>
                  <input
                    id="position-search"
                    type="text"
                    placeholder="Search"
                    value={positionSearch}
                    onChange={(event) => setPositionSearch(event.target.value)}
                  />
                </div>
                <div className="panel__field">
                  <label htmlFor="position-page-size">Rows</label>
                  <select
                    id="position-page-size"
                    value={positionPageSize}
                    onChange={(event) =>
                      setPositionPageSize(Number(event.target.value))
                    }
                  >
                    {[5, 10, 20, 50].map((size) => (
                      <option key={size} value={size}>
                        {size}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <PositionsTable
                positions={pagedPositions}
                selectedSymbol={selectedSymbol}
                onSelectSymbol={handleSelectSymbol}
              />
              <div className="panel__footer">
                <button
                  type="button"
                  className="button"
                  onClick={() => setPositionPage((page) => Math.max(1, page - 1))}
                  disabled={positionPage <= 1}
                >
                  Prev
                </button>
                <span className="panel__page-info">
                  Page {positionPage} of {totalPositionPages}
                </span>
                <button
                  type="button"
                  className="button"
                  onClick={() =>
                    setPositionPage((page) =>
                      Math.min(totalPositionPages, page + 1)
                    )
                  }
                  disabled={positionPage >= totalPositionPages}
                >
                  Next
                </button>
              </div>
            </Panel>
          </div>
        )}
        {(activeTab === "overview" || activeTab === "tranches") && (
          <div className="grid__tranches">
            <Panel
              title="Tranches"
              subtitle={
                selectedSymbol
                  ? `Detected tranche signals for ${selectedSymbol}`
                  : "Detected tranche signals"
              }
              className={
                activeTab === "tranches" ? "panel--stretch panel--wide" : undefined
              }
            >
              {selectedSymbol ? (
                <div className="panel__toolbar">
                  <div className="panel__field">
                    <span className="pill pill--long">{selectedSymbol}</span>
                  </div>
                  <button
                    type="button"
                    className="button"
                    onClick={() => setSelectedSymbol(null)}
                  >
                    Clear
                  </button>
                </div>
              ) : null}
              <TrancheList tranches={tranches.data} />
            </Panel>
          </div>
        )}
        {(activeTab === "overview" || activeTab === "orders") && (
          <div className="grid__orders">
            <Panel
              title="Orders"
              subtitle="Recent execution orders"
              className={
                activeTab === "orders" ? "panel--stretch panel--wide" : undefined
              }
            >
              <div className="panel__toolbar">
                <div className="panel__field">
                  <label htmlFor="order-side">Side</label>
                  <select
                    id="order-side"
                    value={orderSide}
                    onChange={(event) => setOrderSide(event.target.value)}
                  >
                    {orderSideOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="panel__field">
                  <label htmlFor="order-type">Type</label>
                  <select
                    id="order-type"
                    value={orderType}
                    onChange={(event) => setOrderType(event.target.value)}
                  >
                    {orderTypeOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="panel__field">
                  <label htmlFor="order-search">Symbol</label>
                  <input
                    id="order-search"
                    type="text"
                    placeholder="Search"
                    value={orderSearch}
                    onChange={(event) => setOrderSearch(event.target.value)}
                  />
                </div>
                <div className="panel__field">
                  <label htmlFor="order-page-size">Rows</label>
                  <select
                    id="order-page-size"
                    value={orderPageSize}
                    onChange={(event) =>
                      setOrderPageSize(Number(event.target.value))
                    }
                  >
                    {[5, 10, 20, 50].map((size) => (
                      <option key={size} value={size}>
                        {size}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <OrdersTable orders={pagedOrders} />
              <div className="panel__footer">
                <button
                  type="button"
                  className="button"
                  onClick={() => setOrderPage((page) => Math.max(1, page - 1))}
                  disabled={orderPage <= 1}
                >
                  Prev
                </button>
                <span className="panel__page-info">
                  Page {orderPage} of {totalOrderPages}
                </span>
                <button
                  type="button"
                  className="button"
                  onClick={() =>
                    setOrderPage((page) =>
                      Math.min(totalOrderPages, page + 1)
                    )
                  }
                  disabled={orderPage >= totalOrderPages}
                >
                  Next
                </button>
              </div>
            </Panel>
          </div>
        )}
        {activeTab === "backtest" && (
          <div className="grid__backtest">
            <Panel
              title="Backtest"
              subtitle="Run historical simulations for a strategy"
              className="panel--stretch panel--wide"
            >
              <div className="backtest-layout">
                <form className="backtest-form" onSubmit={handleBacktestSubmit}>
                  <div className="backtest-form__header">
                    <h3>Backtest Setup</h3>
                    <p>Define the universe, timeframe, and capital.</p>
                  </div>
                  <div className="backtest-form__fields">
                    <div className="form-field">
                      <label htmlFor="backtest-strategy">Strategy</label>
                      <select
                        id="backtest-strategy"
                        value={backtestStrategy}
                        onChange={(event) =>
                          setBacktestStrategy(event.target.value)
                        }
                      >
                        {[
                          "trend",
                          "breakout",
                          "momentum",
                          "mean_revert",
                          "position_management",
                        ].map((option) => (
                          <option key={option} value={option}>
                            {option}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div className="form-field">
                      <label htmlFor="backtest-data-source">Data Source</label>
                      <select
                        id="backtest-data-source"
                        value={backtestDataSource}
                        onChange={(event) =>
                          setBacktestDataSource(event.target.value)
                        }
                      >
                        <option value="synthetic">Synthetic</option>
                        <option value="zerodha">Zerodha</option>
                      </select>
                    </div>
                    <div className="form-field">
                      <label htmlFor="backtest-symbol">Symbol</label>
                      <input
                        id="backtest-symbol"
                        type="text"
                        placeholder="AAPL"
                        value={backtestSymbol}
                        onChange={(event) =>
                          setBacktestSymbol(event.target.value)
                        }
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor="backtest-timeframe">Timeframe</label>
                      <select
                        id="backtest-timeframe"
                        value={backtestTimeframe}
                        onChange={(event) =>
                          setBacktestTimeframe(event.target.value)
                        }
                      >
                        {["INTRADAY", "DAILY", "WEEKLY", "MONTHLY"].map(
                          (option) => (
                            <option key={option} value={option}>
                              {option}
                            </option>
                          )
                        )}
                      </select>
                    </div>
                    <div className="form-field">
                      <label htmlFor="backtest-start">Start Date</label>
                      <input
                        id="backtest-start"
                        type="date"
                        value={backtestStart}
                        onChange={(event) =>
                          setBacktestStart(event.target.value)
                        }
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor="backtest-end">End Date</label>
                      <input
                        id="backtest-end"
                        type="date"
                        value={backtestEnd}
                        onChange={(event) => setBacktestEnd(event.target.value)}
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor="backtest-capital">Capital</label>
                      <input
                        id="backtest-capital"
                        type="number"
                        min="0"
                        step="0.01"
                        value={backtestCapital}
                        onChange={(event) =>
                          setBacktestCapital(event.target.value)
                        }
                      />
                    </div>
                  </div>
                  <div className="backtest-form__actions">
                    <button
                      type="submit"
                      className="button"
                      disabled={backtestSubmitting}
                    >
                      {backtestSubmitting ? "Running..." : "Run Backtest"}
                    </button>
                    {backtestError ? (
                      <span className="form-status form-status--error">
                        {backtestError}
                      </span>
                    ) : null}
                  </div>
                </form>
                <div className="backtest-results">
                  <div className="backtest-results__header">
                    <h3>Results</h3>
                    <p>Performance metrics and equity curve.</p>
                  </div>
                  {backtestResult ? (
                    <div className="backtest-results__content">
                      <div className="backtest-summary">
                        <span className="pill pill--long">
                          {backtestResult.request.strategy}
                        </span>
                        {backtestResult.request.symbol ? (
                          <span className="pill">
                            {backtestResult.request.symbol}
                          </span>
                        ) : null}
                        {backtestResult.request.start_date ? (
                          <span className="backtest-summary__meta">
                            {backtestResult.request.start_date}
                          </span>
                        ) : null}
                        {backtestResult.request.end_date ? (
                          <span className="backtest-summary__meta">
                            to {backtestResult.request.end_date}
                          </span>
                        ) : null}
                      </div>
                      <div className="backtest-metrics-row">
                        <div className="backtest-metrics">
                          <div className="metric-tile">
                            <span className="metric-tile__label">
                              Total Return
                            </span>
                            <span className="metric-tile__value">
                              {backtestResult.metrics.total_return_pct.toFixed(2)}
                              %
                            </span>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-tile__label">CAGR</span>
                            <span className="metric-tile__value">
                              {backtestResult.metrics.cagr_pct.toFixed(2)}%
                            </span>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-tile__label">
                              Max Drawdown
                            </span>
                            <span className="metric-tile__value">
                              {backtestResult.metrics.max_drawdown_pct.toFixed(2)}
                              %
                            </span>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-tile__label">
                              Win Rate
                            </span>
                            <span className="metric-tile__value">
                              {backtestResult.metrics.win_rate_pct.toFixed(1)}%
                            </span>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-tile__label">Trades</span>
                            <span className="metric-tile__value">
                              {backtestResult.metrics.trades}
                            </span>
                          </div>
                          <div className="metric-tile">
                            <span className="metric-tile__label">
                              Avg Hold (days)
                            </span>
                            <span className="metric-tile__value">
                              {backtestResult.metrics.avg_hold_days.toFixed(1)}
                            </span>
                          </div>
                        </div>
                        <div className="backtest-sparkline">
                          <span className="backtest-sparkline__label">
                            Equity Trend
                          </span>
                          {equitySparkline ? (
                            <svg
                              viewBox={`0 0 ${equitySparkline.width} ${equitySparkline.height}`}
                              role="img"
                              aria-label="Equity trend sparkline"
                            >
                              <polyline
                                points={equitySparkline.points}
                                fill="none"
                                stroke={
                                  backtestResult.metrics.total_return_pct >= 0
                                    ? "var(--accent)"
                                    : "var(--highlight)"
                                }
                                strokeWidth="2"
                              />
                            </svg>
                          ) : (
                            <span className="backtest-sparkline__empty">
                              No data
                            </span>
                          )}
                        </div>
                      </div>
                      {equityChart ? (
                        <div className="backtest-chart">
                          <div className="backtest-chart__header">
                            <span>Equity Curve</span>
                            <button
                              type="button"
                              className="button button--ghost"
                              onClick={() =>
                                setBacktestShowTable((value) => !value)
                              }
                            >
                              {backtestShowTable ? "Hide Table" : "Show Table"}
                            </button>
                          </div>
                          <div className="backtest-chart__plot">
                            <svg
                              viewBox={`0 0 ${equityChart.width} ${equityChart.height}`}
                              role="img"
                              aria-label="Equity curve"
                              onMouseLeave={() => setBacktestHover(null)}
                              onMouseMove={(event) => {
                                const rect = event.currentTarget.getBoundingClientRect();
                                const relativeX = event.clientX - rect.left;
                                const x =
                                  (relativeX / rect.width) * equityChart.width;
                                const nearest = equityChartPoints.reduce<ChartPointData | null>(
                                  (closest, point) => {
                                    if (!closest) {
                                      return point;
                                    }
                                    return Math.abs(point.x - x) <
                                      Math.abs(closest.x - x)
                                      ? point
                                      : closest;
                                  },
                                  null
                                );
                                setBacktestHover(nearest);
                              }}
                            >
                              <g className="chart-grid">
                                {Array.from({ length: 5 }).map((_, index) => {
                                  const y =
                                    equityChart.padding +
                                    (index / 4) *
                                      (equityChart.height -
                                        equityChart.padding * 2);
                                  return (
                                    <line
                                      key={`grid-${index}`}
                                      x1={equityChart.padding}
                                      y1={y}
                                      x2={equityChart.width - equityChart.padding}
                                      y2={y}
                                    />
                                  );
                                })}
                              </g>
                              {equitySegments ? (
                                <line
                                  className="chart-baseline"
                                  x1={equityChart.padding}
                                  y1={equitySegments.baselineY}
                                  x2={equityChart.width - equityChart.padding}
                                  y2={equitySegments.baselineY}
                                />
                              ) : null}
                              <defs>
                                <linearGradient
                                  id="equityFill"
                                  x1="0"
                                  y1="0"
                                  x2="0"
                                  y2="1"
                                >
                                  <stop
                                    offset="0%"
                                    stopColor="rgba(15, 81, 50, 0.3)"
                                  />
                                  <stop
                                    offset="100%"
                                    stopColor="rgba(15, 81, 50, 0.02)"
                                  />
                                </linearGradient>
                              </defs>
                              <path
                                d={`M ${equityChart.points} L ${equityChart.width - equityChart.padding},${equityChart.height - equityChart.padding} L ${equityChart.padding},${equityChart.height - equityChart.padding} Z`}
                                fill="url(#equityFill)"
                              />
                              {equitySegments?.abovePath ? (
                                <path
                                  d={equitySegments.abovePath}
                                  fill="none"
                                  stroke="var(--accent)"
                                  strokeWidth="2"
                                />
                              ) : null}
                              {equitySegments?.belowPath ? (
                                <path
                                  d={equitySegments.belowPath}
                                  fill="none"
                                  stroke="var(--highlight)"
                                  strokeWidth="2"
                                />
                              ) : null}
                              {backtestHover ? (
                                <circle
                                  className="chart-dot"
                                  cx={backtestHover.x}
                                  cy={backtestHover.y}
                                  r={4}
                                />
                              ) : null}
                            </svg>
                            {backtestHover ? (
                              <div
                                className="chart-tooltip"
                                style={{
                                  left: `${(backtestHover.x / equityChart.width) * 100}%`,
                                  top: `${(backtestHover.y / equityChart.height) * 100}%`,
                                }}
                              >
                                <div className="chart-tooltip__date">
                                  {backtestHover.timestamp
                                    ? new Date(
                                        backtestHover.timestamp
                                      ).toLocaleDateString()
                                    : "N/A"}
                                </div>
                                <div>
                                  Equity: {backtestHover.value.toLocaleString()}
                                </div>
                                <div>
                                  Drawdown: {backtestHover.drawdown_pct.toFixed(2)}%
                                </div>
                              </div>
                            ) : null}
                          </div>
                          <div className="backtest-chart__meta">
                            <span>
                              Low: {equityChart.minValue.toLocaleString()}
                            </span>
                            <span>
                              High: {equityChart.maxValue.toLocaleString()}
                            </span>
                          </div>
                        </div>
                      ) : (
                        <div className="empty-state">No equity curve data.</div>
                      )}
                      {backtestShowTable ? (
                        <div className="table-wrap">
                          <table>
                            <thead>
                              <tr>
                                <th>Date</th>
                                <th>Equity</th>
                                <th>Drawdown</th>
                              </tr>
                            </thead>
                            <tbody>
                              {backtestResult.equity_curve.map((point) => (
                                <tr key={point.timestamp}>
                                  <td>
                                    {new Date(
                                      point.timestamp
                                    ).toLocaleDateString()}
                                  </td>
                                  <td>{point.equity.toLocaleString()}</td>
                                  <td>{point.drawdown_pct.toFixed(2)}%</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      ) : null}
                    </div>
                  ) : (
                    <div className="empty-state">No backtest run yet.</div>
                  )}
                </div>
              </div>
            </Panel>
          </div>
        )}
        {activeTab === "portfolio" && (
          <div className="grid__portfolio">
            <Panel
              title="Portfolios"
              subtitle="Add portfolios and manage broker credentials"
              className="panel--stretch panel--wide"
            >
              <div className="portfolio-layout">
                <form className="portfolio-form" onSubmit={handleCreatePortfolio}>
                  <div className="portfolio-form__header">
                    <h3>Add Portfolio</h3>
                    <p>Register a new trading portfolio and broker access.</p>
                  </div>
                  <div className="portfolio-form__fields">
                    <div className="form-field">
                      <label htmlFor="portfolio-name-input">Name</label>
                      <input
                        id="portfolio-name-input"
                        type="text"
                        placeholder="Growth Book"
                        value={portfolioNameInput}
                        onChange={(event) =>
                          setPortfolioNameInput(event.target.value)
                        }
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor="portfolio-amount-input">Amount</label>
                      <input
                        id="portfolio-amount-input"
                        type="number"
                        min="0"
                        step="0.01"
                        placeholder="100000"
                        value={portfolioAmountInput}
                        onChange={(event) =>
                          setPortfolioAmountInput(event.target.value)
                        }
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor="portfolio-api-key-input">API Key</label>
                      <input
                        id="portfolio-api-key-input"
                        type="text"
                        placeholder="broker_api_key"
                        value={portfolioApiKeyInput}
                        onChange={(event) =>
                          setPortfolioApiKeyInput(event.target.value)
                        }
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor="portfolio-secret-input">Secret</label>
                      <input
                        id="portfolio-secret-input"
                        type="password"
                        placeholder="broker_secret"
                        value={portfolioSecretInput}
                        onChange={(event) =>
                          setPortfolioSecretInput(event.target.value)
                        }
                      />
                    </div>
                    <div className="form-field">
                      <label htmlFor="portfolio-token-input">Token</label>
                      <input
                        id="portfolio-token-input"
                        type="password"
                        placeholder="broker_token"
                        value={portfolioTokenInput}
                        onChange={(event) =>
                          setPortfolioTokenInput(event.target.value)
                        }
                      />
                    </div>
                  </div>
                  <div className="portfolio-form__actions">
                    <button
                      type="submit"
                      className="button"
                      disabled={portfolioSubmitting}
                    >
                      {portfolioSubmitting ? "Adding..." : "Add Portfolio"}
                    </button>
                    {portfolioSubmitStatus ? (
                      <span className="form-status">{portfolioSubmitStatus}</span>
                    ) : null}
                    {portfolioSubmitError ? (
                      <span className="form-status form-status--error">
                        {portfolioSubmitError}
                      </span>
                    ) : null}
                  </div>
                </form>
                <div className="portfolio-table">
                  {mergedPortfolioDetails.length === 0 ? (
                    <div className="empty-state">No portfolios available.</div>
                  ) : (
                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Name</th>
                            <th>Amount</th>
                            <th>API Key</th>
                            <th>Secret</th>
                            <th>Token</th>
                            <th>Created</th>
                          </tr>
                        </thead>
                        <tbody>
                          {mergedPortfolioDetails.map((detail) => {
                            const createdLabel =
                              detail.created_at &&
                              detail.created_at !== "mock"
                                ? new Date(detail.created_at).toLocaleString()
                                : detail.created_at || "N/A";
                            return (
                              <tr key={detail.id}>
                                <td>{detail.name}</td>
                                <td>{detail.amount.toLocaleString()}</td>
                                <td>{maskCredential(detail.broker.api_key)}</td>
                                <td>{maskCredential(detail.broker.secret)}</td>
                                <td>{maskCredential(detail.broker.token)}</td>
                                <td>{createdLabel}</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              </div>
            </Panel>
          </div>
        )}
      </main>

      <footer className="footer">
        <div className="footer__status">
          <span className="status-dot" />
          <span>{statusLine}</span>
        </div>
      </footer>

      {trancheModalOpen && selectedSymbol ? (
        <div className="modal" role="dialog" aria-modal="true">
          <button
            type="button"
            className="modal__backdrop"
            onClick={() => setTrancheModalOpen(false)}
            aria-label="Close"
          />
          <div className="modal__content">
            <div className="modal__header">
              <div>
                <h3>{selectedSymbol} Tranches</h3>
                <p>All recorded tranches for the selected symbol.</p>
              </div>
              <button
                type="button"
                className="button"
                onClick={() => setTrancheModalOpen(false)}
              >
                Close
              </button>
            </div>
            {tranches.data.length === 0 ? (
              <div className="empty-state">No tranches found.</div>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Tranche</th>
                      <th>Entry</th>
                      <th>Stop</th>
                      <th>Time</th>
                      <th>Strategy</th>
                    </tr>
                  </thead>
                  <tbody>
                    {tranches.data.map((tranche, index) => (
                      <tr
                        key={`${tranche.symbol}-${tranche.tranche_number}-${index}`}
                      >
                        <td>{tranche.tranche_number}</td>
                        <td>
                          {tranche.entry_zone[0]} - {tranche.entry_zone[1]}
                        </td>
                        <td>{tranche.stop_price}</td>
                        <td>{new Date(tranche.timestamp).toLocaleString()}</td>
                        <td>{tranche.strategy_name}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
