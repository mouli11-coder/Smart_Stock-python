"""Read-only sales analytics and reporting queries for SmartStock."""
from datetime import date
import csv
from database.db_connection import get_connection


def _validate_dates(start_date, end_date):
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except (TypeError, ValueError):
        raise ValueError("Enter dates in YYYY-MM-DD format.")
    if start > end:
        raise ValueError("Start date cannot be after end date.")
    return start_date, end_date


def sales_summary(start_date, end_date):
    start_date, end_date = _validate_dates(start_date, end_date)
    with get_connection() as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS sale_count,
                      COALESCE(SUM(grand_total),0) AS revenue,
                      COALESCE(SUM(discount_amount),0) AS discounts
               FROM sales WHERE status='COMPLETED' AND date(sale_datetime) BETWEEN ? AND ?""",
            (start_date, end_date),
        ).fetchone()
        detail = conn.execute(
            """SELECT COALESCE(SUM(si.quantity),0) AS units,
                      COALESCE(SUM((si.unit_price-si.purchase_price_snapshot)*si.quantity),0) AS profit
               FROM sale_items si JOIN sales s ON s.sale_id=si.sale_id
               WHERE s.status='COMPLETED' AND date(s.sale_datetime) BETWEEN ? AND ?""",
            (start_date, end_date),
        ).fetchone()
        return {
            "sale_count": int(row["sale_count"]),
            "revenue": float(row["revenue"]),
            "discounts": float(row["discounts"]),
            "units": int(detail["units"]),
            "estimated_profit": float(detail["profit"]),
        }


def daily_sales(start_date, end_date):
    start_date, end_date = _validate_dates(start_date, end_date)
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT date(sale_datetime) AS sale_day, COUNT(*) AS sale_count,
                      COALESCE(SUM(grand_total),0) AS revenue
               FROM sales WHERE status='COMPLETED' AND date(sale_datetime) BETWEEN ? AND ?
               GROUP BY date(sale_datetime) ORDER BY sale_day""",
            (start_date, end_date),
        ).fetchall()
        return [dict(r) for r in rows]


def top_products(start_date, end_date, limit=10):
    start_date, end_date = _validate_dates(start_date, end_date)
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT p.product_name, SUM(si.quantity) AS units_sold,
                      SUM(si.line_total) AS revenue,
                      SUM((si.unit_price-si.purchase_price_snapshot)*si.quantity) AS estimated_profit
               FROM sale_items si JOIN sales s ON s.sale_id=si.sale_id
               JOIN products p ON p.product_id=si.product_id
               WHERE s.status='COMPLETED' AND date(s.sale_datetime) BETWEEN ? AND ?
               GROUP BY p.product_id, p.product_name
               ORDER BY units_sold DESC, revenue DESC LIMIT ?""",
            (start_date, end_date, int(limit)),
        ).fetchall()
        return [dict(r) for r in rows]


def payment_breakdown(start_date, end_date):
    start_date, end_date = _validate_dates(start_date, end_date)
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT payment_method, COUNT(*) AS transactions,
                      COALESCE(SUM(grand_total),0) AS amount
               FROM sales WHERE status='COMPLETED' AND date(sale_datetime) BETWEEN ? AND ?
               GROUP BY payment_method ORDER BY amount DESC""",
            (start_date, end_date),
        ).fetchall()
        return [dict(r) for r in rows]


def sales_history(start_date, end_date):
    start_date, end_date = _validate_dates(start_date, end_date)
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT sale_id, invoice_no, sale_datetime, payment_method,
                      subtotal, discount_amount, grand_total, status
               FROM sales WHERE date(sale_datetime) BETWEEN ? AND ?
               ORDER BY sale_datetime DESC, sale_id DESC""",
            (start_date, end_date),
        ).fetchall()
        return [dict(r) for r in rows]


def export_sales_csv(start_date, end_date, file_path):
    records = sales_history(start_date, end_date)
    columns = ["invoice_no", "sale_datetime", "payment_method", "subtotal",
               "discount_amount", "grand_total", "status"]
    with open(file_path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        for record in records:
            writer.writerow({key: record[key] for key in columns})
    return len(records)
