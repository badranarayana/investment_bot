"""Simple wrapper to run the shared pipeline across backtest, paper, and live modes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from time import sleep
from typing import Callable, Sequence

try:
    from app.system_runner import RuntimeMode, SystemRunner
except ImportError:  # pragma: no cover - fallback for script execution
    from system_runner import RuntimeMode, SystemRunner

TimestampProvider = Callable[[], datetime]
StopCondition = Callable[[], bool]


@dataclass(frozen=True)
class PipelineWrapperConfig:
    mode: RuntimeMode
    poll_interval_seconds: float = 1.0
    timestamp_provider: TimestampProvider | None = None
    max_cycles: int | None = None


class PipelineWrapper:
    """Run the same SystemRunner pipeline across backtest, paper, and live."""

    def __init__(self, runner: SystemRunner, config: PipelineWrapperConfig) -> None:
        if config.poll_interval_seconds <= 0:
            raise ValueError("poll_interval_seconds must be positive.")
        self._runner = runner
        self._config = config

    def run(
        self,
        symbols: Sequence[str],
        timestamps: Sequence[datetime] | None = None,
        should_stop: StopCondition | None = None,
    ) -> None:
        if self._config.mode == RuntimeMode.BACKTEST:
            if not timestamps:
                raise ValueError("Backtest requires timestamps.")
            self._runner.run(symbols, timestamps)
            return

        provider = self._config.timestamp_provider or _utc_now
        cycles = 0
        started = False
        try:
            while True:
                if should_stop and should_stop():
                    break
                timestamp = provider()
                if not started:
                    self._runner.start_run(started_at=timestamp)
                    started = True
                self._runner.run(symbols, [timestamp], manage_run_session=False)
                cycles += 1
                if self._config.max_cycles is not None and cycles >= self._config.max_cycles:
                    break
                sleep(self._config.poll_interval_seconds)
        finally:
            if started:
                self._runner.end_run()


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


__all__ = ["PipelineWrapper", "PipelineWrapperConfig"]
