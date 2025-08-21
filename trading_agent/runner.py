import argparse
import sys
import time as time_module
from typing import Optional

from .config import get_alpaca_settings, get_strategy_settings
from .time_utils import is_within_after_hours_et, is_after_specific_pt
from .data import fetch_daily_data, compute_rsi, latest_price_and_change_pct
from .strategy import decide_action
from .broker import get_broker


def run_once(force_dry_run: bool = False) -> int:
	alpaca = get_alpaca_settings()
	settings = get_strategy_settings()
	broker = get_broker(alpaca, force_dry_run=force_dry_run)

	if not (is_within_after_hours_et() and is_after_specific_pt()):
		print("Skipping: outside after-hours window (ET) or before 3:30 PM PT")
		return 0

	equity = broker.get_equity()
	if equity < settings.min_equity_usd:
		print(f"Equity {equity:.2f} < minimum {settings.min_equity_usd:.2f}; not trading")
		return 0

	try:
		md = fetch_daily_data(settings.symbol, lookback_days=max(settings.rsi_window + 2, 30))
		rsi = compute_rsi(md.closes, window=settings.rsi_window)
		current_price, day_change_pct = latest_price_and_change_pct(md.closes)
	except Exception as e:
		print(f"Data fetch/computation unavailable: {e}")
		return 0

	pos = broker.get_position(settings.symbol)
	avg_entry = pos.avg_entry_price if pos else None

	decision = decide_action(
		close_series=md.closes,
		rsi_series=rsi,
		day_change_pct=day_change_pct,
		settings=settings,
		current_price=current_price,
		avg_entry_price=avg_entry,
	)
	print(f"Decision: {decision.action} ({decision.reason}) | price={current_price:.2f} day%={day_change_pct:.2f}")

	if decision.action == "buy" and avg_entry is None:
		order_id = broker.market_buy_notional(settings.symbol, settings.notional_usd, extended_hours=True)
		print(f"Submitted BUY notional ${settings.notional_usd:.2f}: order={order_id}")
	elif decision.action == "sell" and avg_entry is not None:
		order_id = broker.market_sell_all(settings.symbol, extended_hours=True)
		print(f"Submitted SELL all: order={order_id}")
	else:
		print("No order submitted")

	return 0


def main(argv: Optional[list] = None) -> int:
	parser = argparse.ArgumentParser(description="Simple SPY after-hours trading agent")
	parser.add_argument("--dry-run", action="store_true", help="Use dry-run broker even if credentials exist")
	parser.add_argument("--loop-weekly", action="store_true", help="Run every 7 days")
	parser.add_argument("--once", action="store_true", help="Run once and exit (default)")
	args = parser.parse_args(argv)

	if args.loop_weekly and args.once:
		print("Choose either --loop-weekly or --once, not both", file=sys.stderr)
		return 2

	if args.loop_weekly:
		while True:
			code = run_once(force_dry_run=args.dry_run)
			if code != 0:
				return code
			print("Sleeping 7 days...")
			time_module.sleep(7 * 24 * 60 * 60)
		return 0

	return run_once(force_dry_run=args.dry_run)


if __name__ == "__main__":
	sys.exit(main())