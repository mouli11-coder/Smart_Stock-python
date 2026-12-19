from database.db_connection import get_connection

def list_products(search=""):
    with get_connection() as c:
        q = """SELECT * FROM products WHERE is_active=1 AND
        (product_name LIKE ? OR COALESCE(barcode,'') LIKE ? OR COALESCE(sku,'') LIKE ?)
        ORDER BY product_name"""
        p = f"%{search.strip()}%"
        return [dict(r) for r in c.execute(q, (p,p,p)).fetchall()]

def add_product(d):
    with get_connection() as c:
        c.execute("""INSERT INTO products
        (barcode,sku,product_name,category,unit,purchase_price,selling_price,stock_qty,reorder_level)
        VALUES(?,?,?,?,?,?,?,?,?)""",
        (d["barcode"] or None,d["sku"] or None,d["product_name"],d["category"],d["unit"],
         d["purchase_price"],d["selling_price"],d["stock_qty"],d["reorder_level"]))

def update_product(pid,d):
    with get_connection() as c:
        c.execute("""UPDATE products SET barcode=?,sku=?,product_name=?,category=?,unit=?,
        purchase_price=?,selling_price=?,stock_qty=?,reorder_level=?,updated_at=CURRENT_TIMESTAMP
        WHERE product_id=?""",
        (d["barcode"] or None,d["sku"] or None,d["product_name"],d["category"],d["unit"],
         d["purchase_price"],d["selling_price"],d["stock_qty"],d["reorder_level"],pid))

def deactivate_product(pid):
    with get_connection() as c:
        c.execute("UPDATE products SET is_active=0 WHERE product_id=?", (pid,))

def dashboard_summary():
    with get_connection() as c:
        r=c.execute("""SELECT COUNT(*) n, COALESCE(SUM(stock_qty),0) units,
        COALESCE(SUM(stock_qty*purchase_price),0) value FROM products WHERE is_active=1""").fetchone()
        low=c.execute("SELECT COUNT(*) FROM products WHERE is_active=1 AND stock_qty<=reorder_level").fetchone()[0]
        return {"count":r["n"],"units":r["units"],"value":r["value"],"low":low}
