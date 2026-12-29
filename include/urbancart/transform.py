"""T4: read one POS file into valid rows and rejects."""
from __future__ import annotations

import csv
import datetime as dt
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from . import parsing


@dataclass
class Batch:
    """The result of reading one POS file (given: don't change it)."""
    file_name: str
    rows: list[dict] = field(default_factory=list)       # valid, de-duplicated lines
    rejects: list[tuple[int, str]] = field(default_factory=list)   # (line_number, reason)
    rows_read: int = 0
    duplicates: int = 0


def load_catalog(landing_dir) -> dict[str, str]:
    """sku -> unit ('pcs' or 'kg'). Given."""
    with open(Path(landing_dir) / "catalog" / "products.csv", newline="", encoding="utf-8") as f:
        catalog = {}
        for r in csv.DictReader(f):
            sku = r["sku"].strip().upper()
            unit = r["unit"].strip()
            catalog[sku] = unit
        return catalog

def read_sales_file(path, business_date: dt.date, catalog: dict[str, str]) -> Batch:
    """T4. Read one POS file: valid de-duplicated rows, rejects with line numbers (DATASET.md §2)."""
    file_path = Path(path)
    batch = Batch(file_name=file_path.name)
    seen: set[tuple[str, int]] = set()

    with open(file_path, newline="", encoding="utf-8") as f:
        header_line = f.readline()
        delimiter = ";" if ";" in header_line else ","
        f.seek(0)
        reader = csv.DictReader(f, delimiter=delimiter)

        for line_number, row in enumerate(reader, start=2):
            batch.rows_read += 1

            
            try:
                sold_at = parsing.parse_sold_at(row["sold_at"])
            except ValueError:
                batch.rejects.append((line_number, "BAD_TIMESTAMP"))
                continue

            
            if parsing.business_date_of(sold_at) != business_date:
                batch.rejects.append((line_number, "WRONG_DATE"))
                continue

           
            sku = "".join(row["sku"].split()).upper()
            if sku not in catalog:
                batch.rejects.append((line_number, "UNKNOWN_SKU"))
                continue
            unit = catalog[sku]

            
            try:
                qty = parsing.parse_qty(row["qty"], unit)
            except ValueError:
                batch.rejects.append((line_number, "BAD_QTY"))
                continue

            
            try:
                unit_price = parsing.parse_price(row["unit_price"])
            except ValueError:
                batch.rejects.append((line_number, "BAD_PRICE"))
                continue

            
            try:
                discount = parsing.parse_discount(row["discount"])
            except ValueError:
                batch.rejects.append((line_number, "BAD_DISCOUNT"))
                continue

            receipt_id = row["receipt_id"].strip()
            line_no = int(row["line_no"].strip())
            key = (receipt_id, line_no)
            if key in seen:
                batch.duplicates += 1
                continue
            seen.add(key)

            amount = (qty * unit_price * (Decimal("1") - discount)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            payment = (row.get("payment") or "").strip().upper()

            batch.rows.append({
                "receipt_id": receipt_id,
                "line_no": line_no,
                "sold_at": sold_at,
                "sku": sku,
                "qty": qty,
                "unit_price": unit_price,
                "discount": discount,
                "amount": amount,
                "payment": payment,
            })

    return batch