"""Utility seeder for simple UI test data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import random
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import (
    BrokerCredentials,
    Order,
    OrderSide,
    OrderType,
    Portfolio,
    PortfolioDecision,
    Position,
    PositionIntent,
    PositionIntentStatus,
    PositionStatus,
    PositionTranche,
    RiskDecision,
    RiskState,
    Signal,
    SignalConfidence,
    SignalDirection,
    Strategy,
    StrategyConfiguration,
    StrategyScope,
    TradeDirection,
    TrancheStatus,
)


@dataclass(frozen=True)
class SeedSummary:
    portfolios: int
    positions: int
    signals: int
    orders: int
    tranches: int


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _suffix() -> str:
    return uuid.uuid4().hex[:6]


class DatabaseSeeder:
    def __init__(self, seed: int | None = 42) -> None:
        self._random = random.Random(seed)

    def seed(
        self,
        session: Session,
        portfolio_count: int = 2,
        symbols_per_portfolio: int = 2,
        commit: bool = True,
    ) -> SeedSummary:
        now = _now()
        strategy_pack = self._ensure_strategies(session)

        positions_created = 0
        signals_created = 0
        orders_created = 0
        tranches_created = 0

        symbol_pool = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ITC", "LT", "ICICIBANK"]
        sector_pool = ["TECH", "FINANCE", "INDUSTRIAL", "CONSUMER"]

        for index in range(portfolio_count):
            portfolio = Portfolio(
                name=f"Demo Portfolio {index + 1} {_suffix()}",
                base_capital=100000.0 + (index * 25000.0),
            )
            credentials = BrokerCredentials(
                broker="demo",
                api_key=f"demo_key_{_suffix()}",
                secret=f"demo_secret_{_suffix()}",
                token=f"demo_token_{_suffix()}",
                is_active=True,
                portfolio=portfolio,
            )
            session.add(portfolio)
            session.add(credentials)

            selected_symbols = self._random.sample(symbol_pool, k=symbols_per_portfolio)
            for offset, symbol in enumerate(selected_symbols):
                sector = sector_pool[(index + offset) % len(sector_pool)]
                strategy, config = strategy_pack[(index + offset) % len(strategy_pack)]
                entry_price = 100.0 + (index * 10) + offset * 5.0
                stop_price = entry_price - 2.5
                signal_time = now - timedelta(minutes=5 * (offset + 1))

                signal = Signal(
                    portfolio_id=portfolio.id,
                    strategy_id=strategy.id,
                    strategy_config_id=config.id,
                    strategy_name=strategy.name,
                    symbol=symbol,
                    direction=SignalDirection.LONG,
                    entry_low=entry_price - 0.5,
                    entry_high=entry_price + 0.5,
                    invalidation_price=stop_price,
                    confidence=SignalConfidence.MEDIUM,
                    timestamp=signal_time,
                    tags=["demo"],
                )
                session.add(signal)
                signals_created += 1

                risk_decision = RiskDecision(
                    signal=signal,
                    approved=True,
                    reason="Seeded approval",
                    quantity=100,
                    risk_amount=250.0,
                    stop_distance=2.5,
                    portfolio_risk_pct_after=0.01,
                    symbol_risk_pct_after=0.01,
                )
                session.add(risk_decision)

                intent = PositionIntent(
                    risk_decision=risk_decision,
                    symbol=symbol,
                    sector=sector,
                    direction=TradeDirection.LONG,
                    entry_price=entry_price,
                    stop_price=stop_price,
                    max_quantity=100,
                    initial_quantity=50,
                    status=PositionIntentStatus.OPEN,
                    timestamp=signal_time,
                )
                session.add(intent)

                portfolio_decision = PortfolioDecision(
                    position_intent=intent,
                    allowed=True,
                    reason="Seeded approval",
                    risk_state=RiskState.NORMAL,
                    timestamp=signal_time,
                )
                session.add(portfolio_decision)

                position = Position(
                    portfolio=portfolio,
                    symbol=symbol,
                    sector=sector,
                    direction=TradeDirection.LONG,
                    entry_price=entry_price,
                    stop_price=stop_price,
                    max_quantity=100,
                    initial_quantity=50,
                    current_quantity=50,
                    avg_entry_price=entry_price,
                    status=PositionStatus.OPEN,
                    opened_at=signal_time,
                    strategy=strategy,
                    strategy_configuration=config,
                )
                session.add(position)
                positions_created += 1

                tranche_one = PositionTranche(
                    position=position,
                    tranche_number=1,
                    quantity=25,
                    entry_price=entry_price,
                    entry_time=signal_time,
                    stop_price=stop_price,
                    strategy_name=strategy.name,
                    status=TrancheStatus.OPEN,
                )
                tranche_two = PositionTranche(
                    position=position,
                    tranche_number=2,
                    quantity=25,
                    entry_price=entry_price + 0.5,
                    entry_time=signal_time + timedelta(minutes=2),
                    stop_price=stop_price,
                    strategy_name=strategy.name,
                    status=TrancheStatus.OPEN,
                )
                session.add(tranche_one)
                session.add(tranche_two)
                tranches_created += 2

                order = Order(
                    position_intent=intent,
                    portfolio=portfolio,
                    symbol=symbol,
                    side=OrderSide.BUY,
                    order_type=OrderType.MARKET,
                    price=entry_price,
                    quantity=50,
                    tag=f"seed-{symbol}-{_suffix()}",
                    timestamp=signal_time,
                )
                session.add(order)
                orders_created += 1

        if commit:
            session.commit()

        return SeedSummary(
            portfolios=portfolio_count,
            positions=positions_created,
            signals=signals_created,
            orders=orders_created,
            tranches=tranches_created,
        )

    def _ensure_strategies(
        self,
        session: Session,
    ) -> list[tuple[Strategy, StrategyConfiguration]]:
        names = ["trend", "breakout"]
        results: list[tuple[Strategy, StrategyConfiguration]] = []

        for name in names:
            strategy = session.scalar(select(Strategy).where(Strategy.name == name))
            if strategy is None:
                strategy = Strategy(name=name, description=f"Seeded {name} strategy", is_active=True)
                session.add(strategy)
                session.flush()

            config = session.scalar(
                select(StrategyConfiguration)
                .where(
                    StrategyConfiguration.strategy_id == strategy.id,
                    StrategyConfiguration.scope == StrategyScope.GLOBAL,
                    StrategyConfiguration.version == 1,
                )
            )
            if config is None:
                config = StrategyConfiguration(
                    strategy=strategy,
                    scope=StrategyScope.GLOBAL,
                    version=1,
                    name="default",
                    config_json={"seeded": True, "strategy": name},
                    is_active=True,
                )
                session.add(config)
                session.flush()

            results.append((strategy, config))

        return results

if __name__ == "__main__":
    from database import DatabaseSeeder, get_engine, get_session_factory
    session = get_session_factory(get_engine())()
    DatabaseSeeder().seed(session)
    session.close()

