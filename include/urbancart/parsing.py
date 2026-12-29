"""T3: parse the POS values. Every function raises ValueError for a value it can't accept."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Tashkent")



def parse_sold_at(text: str) -> dt.datetime:
    """'2026-12-05 14:40:47', '05.12.2026 14:40:47' (Tashkent), '2026-12-05T09:40:47Z',
    '2026-12-05T14:40:47+05:00'  ->  timezone-aware datetime in Asia/Tashkent."""
    s = text.strip()
    if not s:
        raise ValueError
    
    if "T" in s:
        if s.upper().endswith("Z"):
            s = s[:-1] + "+00:00"
        parsed = dt.datetime.fromisoformat(s)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=TZ)
        return parsed.astimezone(TZ)
    elif "-" in s:
        return dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=TZ)
    elif "." in s:
        return dt.datetime.strptime(s, "%d.%m.%Y %H:%M:%S").replace(tzinfo=TZ)
    else:
        raise ValueError(f"bad timestamp: {text!r}")
    


def business_date_of(ts: dt.datetime) -> dt.date:
    """The business day of a timestamp: it runs from 04:00 to 03:59:59 next day, Tashkent time."""
    local = ts.replace(tzinfo=TZ) if ts.tzinfo is None else ts.astimezone(TZ)
    return (local - dt.timedelta(hours=4)).date()


def parse_decimal(text: str) -> Decimal:
    """'12500' -> 12500, '0,848' -> 0.848, '-2' -> -2. Anything else -> ValueError."""
    if not isinstance(text, str):
        raise ValueError(f"invalid decimal: {text!r}")
    s = text.strip()
    if not s:
        raise ValueError(f"invalid decimal: {text!r}")

    body = s[1:] if s.startswith("-") else s
    if not body:
        raise ValueError(f"invalid decimal: {text!r}")

    if "," in body and "." in body:
        raise ValueError(f"invalid decimal: {text!r}")

    normalized = body.replace(",", ".")
    parts = normalized.split(".")
    if len(parts) > 2:
        raise ValueError(f"invalid decimal: {text!r}")
    for part in parts:
        if not part.isascii() or not part.isdigit():
            raise ValueError(f"invalid decimal: {text!r}")

    return Decimal(s.replace(",", "."))


def parse_qty(text: str, unit: str) -> Decimal:
    """Not 0; a whole number when unit == 'pcs'. Negative = refund."""
    value = parse_decimal(text)
    if value == 0:
        raise ValueError("qty cannot be 0")
    if unit == "pcs" and value != value.to_integral_value():
        raise ValueError(f"fractional qty for pcs product: {text!r}")
    return value


def parse_price(text: str) -> Decimal:
    """Greater than 0."""
    value = parse_decimal(text)
    if value <= 0:
        raise ValueError(f"price must be > 0: {text!r}")
    return value


def parse_discount(text: str) -> Decimal:
    """'' -> 0, '0.15' / '0,15' / '15%' -> 0.15. Must be >= 0 and < 1."""
    if not isinstance(text, str):
        raise ValueError(f"invalid discount: {text!r}")
    s = text.strip()
    if s == "":
        return Decimal("0")
    if s.endswith("%"):
        num_text = s[:-1]
        if num_text != num_text.strip():
            raise ValueError(f"invalid discount: {text!r}")
        value = parse_decimal(num_text) / Decimal("100")
    else:
        value = parse_decimal(s)
    if not (Decimal("0") <= value < Decimal("1")):
        raise ValueError(f"discount out of range [0, 1): {text!r}")
    return value
