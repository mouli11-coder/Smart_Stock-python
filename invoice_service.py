from database.db_connection import get_connection

DEFAULTS = {"business_name": "SmartStock Retail Store", "business_address": "", "business_phone": "", "business_gstin": ""}

def get_invoice_settings():
    with get_connection() as conn:
        rows = conn.execute("SELECT setting_key, setting_value FROM app_settings").fetchall()
    values = DEFAULTS.copy()
    values.update({r["setting_key"]: r["setting_value"] or "" for r in rows if r["setting_key"] in DEFAULTS})
    return values

def save_invoice_settings(values):
    clean = {k: str(values.get(k, "")).strip() for k in DEFAULTS}
    if not clean["business_name"]:
        raise ValueError("Business name is required.")
    with get_connection() as conn:
        for key, value in clean.items():
            conn.execute("INSERT INTO app_settings(setting_key, setting_value) VALUES(?, ?) ON CONFLICT(setting_key) DO UPDATE SET setting_value=excluded.setting_value", (key, value))
    return clean

def generate_barcode(product_name, barcode_value):
    from pathlib import Path
    from config import ROOT
    try:
        import barcode
        from barcode.writer import ImageWriter
    except ImportError as exc:
        raise RuntimeError("Barcode package missing. Run: pip install python-barcode Pillow") from exc
    if not barcode_value or not str(barcode_value).strip():
        raise ValueError("This product has no barcode. Add a barcode in Products & Inventory first.")
    out = ROOT / "data" / "exports" / "barcodes"
    out.mkdir(parents=True, exist_ok=True)
    code = barcode.get("code128", str(barcode_value), writer=ImageWriter())
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in str(product_name))[:40]
    return code.save(str(out / f"{safe}_{barcode_value}"))
