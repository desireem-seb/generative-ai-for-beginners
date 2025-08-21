import os
from dataclasses import dataclass
from typing import Optional

try:
	from dotenv import load_dotenv
except Exception:  # pragma: no cover - optional
	def load_dotenv() -> None:  # type: ignore
		return None


load_dotenv()


@dataclass
class AlpacaSettings:
	api_key: Optional[str]
	api_secret: Optional[str]
	base_url: str
	paper: bool


@dataclass
class StrategySettings:
	symbol: str = "SPY"
	rsi_window: int = 14
	rsi_buy_threshold: float = 30.0
	buy_drop_pct: float = 2.0
	gain_take_profit_pct: float = 3.0
	stop_loss_pct: float = 2.0
	notional_usd: float = 25.0
	min_equity_usd: float = 25.0


def read_bool(value: Optional[str], default: bool) -> bool:
	if value is None:
		return default
	lower = value.strip().lower()
	if lower in {"1", "true", "yes", "y", "on"}:
		return True
	if lower in {"0", "false", "no", "n", "off"}:
		return False
	return default


def get_alpaca_settings() -> AlpacaSettings:
	api_key = os.getenv("ALPACA_API_KEY")
	api_secret = os.getenv("ALPACA_API_SECRET")
	base_url = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")
	paper = read_bool(os.getenv("ALPACA_PAPER"), True)
	return AlpacaSettings(api_key=api_key, api_secret=api_secret, base_url=base_url, paper=paper)


def get_strategy_settings() -> StrategySettings:
	return StrategySettings(
		symbol=os.getenv("SYMBOL", "SPY"),
		rsi_window=int(os.getenv("RSI_WINDOW", "14")),
		rsi_buy_threshold=float(os.getenv("RSI_BUY_THRESHOLD", "30")),
		buy_drop_pct=float(os.getenv("BUY_DROP_PCT", "2.0")),
		gain_take_profit_pct=float(os.getenv("GAIN_TAKE_PROFIT_PCT", "3.0")),
		stop_loss_pct=float(os.getenv("STOP_LOSS_PCT", "2.0")),
		notional_usd=float(os.getenv("NOTIONAL_USD", "25.0")),
		min_equity_usd=float(os.getenv("MIN_EQUITY_USD", "25.0")),
	)