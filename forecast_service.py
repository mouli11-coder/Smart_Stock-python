"""Demand forecasting with a transparent moving-average baseline and optional ML."""
from datetime import date, timedelta
import math
from database.db_connection import get_connection


def list_forecast_products():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT product_id, product_name FROM products WHERE is_active=1 ORDER BY product_name"
        ).fetchall()
        return [dict(row) for row in rows]


def product_demand_history(product_id, lookback_days=60):
    end_day = date.today()
    start_day = end_day - timedelta(days=lookback_days - 1)
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT date(s.sale_datetime) AS sale_day, SUM(si.quantity) AS units
               FROM sale_items si JOIN sales s ON s.sale_id = si.sale_id
               WHERE si.product_id=? AND s.status='COMPLETED'
                 AND date(s.sale_datetime) BETWEEN ? AND ?
               GROUP BY date(s.sale_datetime) ORDER BY sale_day""",
            (product_id, start_day.isoformat(), end_day.isoformat()),
        ).fetchall()
        product = conn.execute(
            "SELECT product_name, stock_qty, reorder_level FROM products WHERE product_id=? AND is_active=1",
            (product_id,),
        ).fetchone()
    if product is None:
        raise ValueError("Product not found or inactive.")
    by_day = {r["sale_day"]: int(r["units"] or 0) for r in rows}
    calendar = []
    for offset in range(lookback_days):
        day = start_day + timedelta(days=offset)
        calendar.append({"sale_day": day.isoformat(), "units": by_day.get(day.isoformat(), 0)})
    return dict(product), calendar, start_day, end_day


def _ml_predictions(history, horizon):
    """Random-forest autoregression; return None unless history is sufficient."""
    values = [int(row["units"]) for row in history]
    positive_days = sum(value > 0 for value in values)
    if len(values) < 30 or positive_days < 10:
        return None
    try:
        from sklearn.ensemble import RandomForestRegressor
        import numpy as np
        features, targets = [], []
        for i in range(7, len(values)):
            day = date.fromisoformat(history[i]["sale_day"])
            features.append([i, day.weekday(), values[i-1], values[i-7], sum(values[i-7:i])/7])
            targets.append(values[i])
        if len(features) < 20:
            return None
        model = RandomForestRegressor(n_estimators=120, random_state=42, min_samples_leaf=2)
        model.fit(np.asarray(features), np.asarray(targets))
        rolling = values[:]
        predictions = []
        last_day = date.fromisoformat(history[-1]["sale_day"])
        for step in range(1, horizon + 1):
            idx = len(values) + step - 1
            future_day = last_day + timedelta(days=step)
            x = [[idx, future_day.weekday(), rolling[-1], rolling[-7], sum(rolling[-7:])/7]]
            predicted = max(0.0, float(model.predict(x)[0]))
            predictions.append(predicted)
            rolling.append(predicted)
        return predictions
    except Exception:
        return None


def forecast_product(product_id, horizon_days=7, lookback_days=60, lead_time_days=7):
    if not 1 <= int(horizon_days) <= 90:
        raise ValueError("Forecast period must be between 1 and 90 days.")
    if not 1 <= int(lead_time_days) <= 60:
        raise ValueError("Lead time must be between 1 and 60 days.")
    product, history, start_day, end_day = product_demand_history(product_id, lookback_days)
    total_units = sum(int(row["units"] or 0) for row in history)
    average_daily = total_units / lookback_days
    predictions = _ml_predictions(history, int(horizon_days))
    method = "Random Forest ML" if predictions is not None else "60-day moving-average baseline"
    if predictions is None:
        predictions = [average_daily] * int(horizon_days)
    expected = sum(predictions)
    reorder_target = int(math.ceil(average_daily * int(lead_time_days))) + int(product["reorder_level"])
    reorder_qty = max(0, reorder_target - int(product["stock_qty"]))
    future_dates = [(end_day + timedelta(days=i)).isoformat() for i in range(1, int(horizon_days)+1)]
    return {
        "product_name": product["product_name"], "stock_qty": int(product["stock_qty"]),
        "reorder_level": int(product["reorder_level"]), "history_units": total_units,
        "history_days": lookback_days, "average_daily": average_daily,
        "horizon_days": int(horizon_days), "expected_demand": expected,
        "reorder_target": reorder_target, "reorder_qty": reorder_qty,
        "history": history, "forecast_dates": future_dates, "predictions": predictions,
        "start_date": start_day.isoformat(), "end_date": end_day.isoformat(),
        "has_sales_history": total_units > 0, "model_name": method,
    }


def inventory_recommendations(lead_time_days=7):
    products = list_forecast_products()
    results = []
    for product in products:
        results.append(forecast_product(product["product_id"], 7, 60, lead_time_days))
    return sorted(results, key=lambda row: (row["reorder_qty"] == 0, -row["reorder_qty"], row["product_name"]))
