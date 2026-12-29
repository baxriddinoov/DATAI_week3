"""T7: the daily report that operations reads every morning."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal


def build_report(conn, business_date: dt.date, expected: list[str], files: dict) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT store_id, rows_loaded, rows_rejected, duplicates
            FROM urbancart.load_audit
            WHERE business_date = %s
            ORDER BY store_id
            """,
            (business_date,),
        )
        audit_rows = cur.fetchall()

        cur.execute(
            """
            SELECT reason, COUNT(*)
            FROM urbancart.rejects
            WHERE business_date = %s
            GROUP BY reason
            ORDER BY reason
            """,
            (business_date,),
        )
        reject_rows = cur.fetchall()

        cur.execute(
            """
            SELECT COALESCE(SUM(net_amount), 0)
            FROM urbancart.daily_store_sales
            WHERE business_date = %s
            """,
            (business_date,),
        )
        net_total = cur.fetchone()[0]

    expected_sorted = sorted(expected)
    loaded_stores = [row[0] for row in audit_rows]
    missing_stores = sorted(set(expected_sorted) - set(loaded_stores))
    ignored_files = sorted(
        path.name for store_id, path in files.items() if store_id not in expected_sorted
    )

    rows_loaded = sum(row[1] for row in audit_rows)
    rows_rejected = sum(row[2] for row in audit_rows)
    duplicates = sum(row[3] for row in audit_rows)
    rejects_by_reason = {reason: count for reason, count in reject_rows}

    if not isinstance(net_total, Decimal):
        net_total = Decimal(str(net_total))

    return {
        "business_date": business_date.isoformat(),
        "expected_stores": expected_sorted,
        "loaded_stores": loaded_stores,
        "missing_stores": missing_stores,
        "ignored_files": ignored_files,
        "rows_loaded": rows_loaded,
        "rows_rejected": rows_rejected,
        "duplicates": duplicates,
        "rejects_by_reason": rejects_by_reason,
        "net_amount": f"{net_total:.2f}",
    }