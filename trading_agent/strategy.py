from dataclasses import dataclass
from typing import Optional

from .config import StrategySettings


@dataclass
class Decision:
	action: str  # "buy" | "sell" | "hold"
	reason: str


def decide_action(
	close_series: "object",
	rsi_series: "object",
	day_change_pct: float,
	settings: StrategySettings,
	current_price: float,
	avg_entry_price: Optional[float],
) -> Decision:
	latest_rsi = float(getattr(rsi_series.dropna(), "iloc")[-1])
	is_holding = avg_entry_price is not None and avg_entry_price > 0

	if not is_holding:
		if day_change_pct <= -abs(settings.buy_drop_pct):
			return Decision("buy", f"Day change {day_change_pct:.2f}% <= -{settings.buy_drop_pct}%")
		if latest_rsi <= settings.rsi_buy_threshold:
			return Decision("buy", f"RSI {latest_rsi:.2f} <= {settings.rsi_buy_threshold}")
		return Decision("hold", "No buy signal and not holding")

	change_from_entry_pct = ((current_price - avg_entry_price) / avg_entry_price) * 100.0
	if change_from_entry_pct >= abs(settings.gain_take_profit_pct):
		return Decision("sell", f"Take-profit hit {change_from_entry_pct:.2f}% >= {settings.gain_take_profit_pct}%")
	if change_from_entry_pct <= -abs(settings.stop_loss_pct):
		return Decision("sell", f"Stop-loss hit {change_from_entry_pct:.2f}% <= -{settings.stop_loss_pct}%")
	return Decision("hold", "No sell signal while holding")