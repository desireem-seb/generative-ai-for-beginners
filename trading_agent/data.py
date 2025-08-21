from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

try:
	import pandas as pd  # type: ignore
except Exception:  # pragma: no cover - optional dependency
	pd = None  # type: ignore

try:
	import yfinance as yf
except Exception:  # pragma: no cover - optional dependency
	yf = None  # type: ignore


@dataclass
class MarketData:
	closes: "pd.Series"
	full_df: "pd.DataFrame"


def _require_pandas() -> None:
	if pd is None:
		raise RuntimeError("pandas is not installed; data operations are unavailable")


def fetch_daily_data(symbol: str, lookback_days: int = 60) -> MarketData:
	if yf is None:
		raise RuntimeError("yfinance is not installed; cannot fetch market data")
	period = "90d" if lookback_days > 60 else "60d"
	df = yf.download(tickers=symbol, period=period, interval="1d", auto_adjust=False, progress=False)
	if df is None or df.empty:
		raise RuntimeError(f"No data returned for {symbol}")
	closes = df["Close"].dropna()
	return MarketData(closes=closes, full_df=df)


def compute_rsi(close_prices: "pd.Series", window: int = 14) -> "pd.Series":
	_require_pandas()
	if len(close_prices) < window + 1:
		raise ValueError("Not enough data to compute RSI")
	returns = close_prices.diff()
	gains = returns.clip(lower=0.0)
	losses = -returns.clip(upper=0.0)
	avg_gain = gains.ewm(alpha=1 / window, adjust=False).mean()
	avg_loss = losses.ewm(alpha=1 / window, adjust=False).mean()
	rs = avg_gain / (avg_loss + 1e-12)
	rsi = 100 - (100 / (1 + rs))
	return rsi


def latest_price_and_change_pct(close_prices: "pd.Series") -> Tuple[float, float]:
	_require_pandas()
	last_two = close_prices.tail(2)
	if len(last_two) < 2:
		raise ValueError("Need at least two data points to compute change")
	prev, curr = float(last_two.iloc[0]), float(last_two.iloc[1])
	change_pct = ((curr - prev) / prev) * 100.0
	return curr, change_pct