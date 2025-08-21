import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .config import AlpacaSettings


try:
	import alpaca_trade_api as tradeapi  # type: ignore
except Exception:  # pragma: no cover - optional dep at runtime
	tradeapi = None  # type: ignore


@dataclass
class Position:
	symbol: str
	qty: float
	avg_entry_price: float


class Broker:
	def get_equity(self) -> float:
		raise NotImplementedError

	def get_position(self, symbol: str) -> Optional[Position]:
		raise NotImplementedError

	def market_buy_notional(self, symbol: str, notional_usd: float, extended_hours: bool = True) -> str:
		raise NotImplementedError

	def market_sell_all(self, symbol: str, extended_hours: bool = True) -> str:
		raise NotImplementedError


class AlpacaBroker(Broker):
	def __init__(self, settings: AlpacaSettings):
		if tradeapi is None:
			raise RuntimeError("alpaca-trade-api package not available")
		if not settings.api_key or not settings.api_secret:
			raise RuntimeError("Missing Alpaca API credentials")
		self._client = tradeapi.REST(
			settings.api_key,
			settings.api_secret,
			base_url=settings.base_url,
		)

	def get_equity(self) -> float:
		acct = self._client.get_account()
		return float(acct.equity)

	def get_position(self, symbol: str) -> Optional[Position]:
		try:
			pos = self._client.get_position(symbol)
			return Position(symbol=symbol, qty=float(pos.qty), avg_entry_price=float(pos.avg_entry_price))
		except Exception:
			return None

	def market_buy_notional(self, symbol: str, notional_usd: float, extended_hours: bool = True) -> str:
		order = self._client.submit_order(
			symbol=symbol,
			notional=str(notional_usd),
			side="buy",
			type="market",
			time_in_force="day",
			extended_hours=extended_hours,
		)
		return str(order.id)

	def market_sell_all(self, symbol: str, extended_hours: bool = True) -> str:
		pos = self.get_position(symbol)
		if not pos or pos.qty <= 0:
			raise RuntimeError("No position to sell")
		order = self._client.submit_order(
			symbol=symbol,
			qty=str(pos.qty),
			side="sell",
			type="market",
			time_in_force="day",
			extended_hours=extended_hours,
		)
		return str(order.id)


class DryRunBroker(Broker):
	"""Very simple local JSON-backed state for demo and dry runs."""

	def __init__(self, state_path: Optional[Path] = None, starting_equity: float = 1000.0):
		self._state_path = state_path or Path(os.getenv("TRADER_STATE", "/workspace/trading_state.json"))
		self._equity = starting_equity
		self._state = {"positions": {}}  # symbol -> {qty, avg_entry_price}
		self._load()

	def _load(self) -> None:
		if self._state_path.exists():
			try:
				self._state = json.loads(self._state_path.read_text())
			except Exception:
				self._state = {"positions": {}}

	def _save(self) -> None:
		try:
			self._state_path.write_text(json.dumps(self._state))
		except Exception:
			pass

	def get_equity(self) -> float:
		return float(self._equity)

	def get_position(self, symbol: str) -> Optional[Position]:
		pos = self._state.get("positions", {}).get(symbol)
		if not pos:
			return None
		return Position(symbol=symbol, qty=float(pos["qty"]), avg_entry_price=float(pos["avg_entry_price"]))

	def market_buy_notional(self, symbol: str, notional_usd: float, extended_hours: bool = True) -> str:
		pos = self._state.setdefault("positions", {}).get(symbol)
		price = float(notional_usd)  # notional used as proxy; no price feed here
		qty_delta = notional_usd / max(price, 1e-9)
		if not pos:
			self._state["positions"][symbol] = {"qty": qty_delta, "avg_entry_price": price}
		else:
			qty = float(pos["qty"]) + qty_delta
			avg = float(pos["avg_entry_price"])
			new_avg = (avg * float(pos["qty"]) + price * qty_delta) / max(qty, 1e-9)
			self._state["positions"][symbol] = {"qty": qty, "avg_entry_price": new_avg}
		self._save()
		return "dryrun-buy"

	def market_sell_all(self, symbol: str, extended_hours: bool = True) -> str:
		if symbol in self._state.get("positions", {}):
			del self._state["positions"][symbol]
			self._save()
			return "dryrun-sell"
		raise RuntimeError("No position to sell")


def get_broker(alpaca: AlpacaSettings, force_dry_run: bool = False):
	if force_dry_run:
		return DryRunBroker()
	if tradeapi is None:
		return DryRunBroker()
	if not alpaca.api_key or not alpaca.api_secret:
		return DryRunBroker()
	return AlpacaBroker(alpaca)