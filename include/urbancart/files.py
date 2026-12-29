"""T1-T2: find the POS files of a business day and decide whether enough stores have arrived."""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path


def list_sales_files(landing_dir, business_date: dt.date) -> dict[str, Path]:
    """T1. {store_id: path} of the files that count for this business day (DATASET.md §2)."""
    day_dir = Path(landing_dir) / "sales" / business_date.isoformat()
    if not day_dir.is_dir():
        return {}
    
    best: dict[str, tuple[int, Path]] = {}
    
    for entry in day_dir.iterdir():
        if not entry.is_file() or entry.stat().st_size == 0:
            continue
        
        if not entry.name.lower().endswith(".csv"):
            continue
        
        stem = entry.stem.lower()
        if "_v" in stem:
            parts = stem.split("_v")
            if len(parts) != 2 or not parts[1].isdigit():
                continue
            store_id = parts[0].upper()
            version = int(parts[1])
        else:
            store_id = stem.upper()
            version = 1
            
        if not store_id.isalnum():
            continue

        if store_id not in best or version > best[store_id][0]:
            best[store_id] = (version, entry)

    result = {}
    for store_id, (version, path) in best.items():
        result[store_id] = path
    return result


def expected_stores(landing_dir, business_date: dt.date) -> list[str]:
    path = Path(landing_dir) / "stores.csv"
    result: list[str] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            opened_on = dt.date.fromisoformat(row["opened_on"].strip())
            closed_text = (row.get("closed_on") or "").strip()
            closed_on = dt.date.fromisoformat(closed_text) if closed_text else None
            if opened_on <= business_date and (closed_on is None or business_date < closed_on):
                result.append(row["store_id"].strip().upper())
    return sorted(result)

    
    
def sales_ready(landing_dir, business_date: dt.date, min_share: float) -> bool:
    """T2. True when files from at least `min_share` of the expected stores have arrived."""
    expected = expected_stores(landing_dir, business_date)
    if not expected: 
        return True
    found = list_sales_files(landing_dir, business_date)
    arrived = sum(1 for store_id in expected if store_id in found)
    return (arrived / len(expected)) >= min_share


