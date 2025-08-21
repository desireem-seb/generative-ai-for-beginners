from datetime import datetime, time
from typing import Tuple

try:
	from zoneinfo import ZoneInfo  # Python 3.9+
except Exception:  # pragma: no cover - very old Python
	ZoneInfo = None  # type: ignore


EASTERN_TZ = ZoneInfo("America/New_York") if ZoneInfo else None
PACIFIC_TZ = ZoneInfo("America/Los_Angeles") if ZoneInfo else None


def now_eastern() -> datetime:
	if EASTERN_TZ is None:
		return datetime.utcnow()
	return datetime.now(tz=EASTERN_TZ)


def is_within_after_hours_et(start_end: Tuple[time, time] = (time(16, 0), time(20, 0))) -> bool:
	start, end = start_end
	now_et = now_eastern().time()
	return (now_et >= start) and (now_et <= end)


def is_after_specific_pt(target: time = time(15, 30)) -> bool:
	if PACIFIC_TZ is None:
		# Fallback to UTC comparison by approximating PT as UTC-8/UTC-7; treat as always true
		return True
	return datetime.now(tz=PACIFIC_TZ).time() >= target