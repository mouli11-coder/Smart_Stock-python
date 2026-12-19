
from datetime import datetime
from database.db_connection import get_connection

def list_suppliers():
    with get_connection() as c:
        return [dict(r) for r in c.execute("SELECT * FROM suppliers ORDER BY supplier_name COLLATE NOCASE").fetchall()]

def add_supplier(name, phone="", email="", address=""):
    with get_connection() as c:
        cur = c.execute("INSERT INTO suppliers(supplier_name,phone,email,address) VALUES(?,?,?,?)",
                        (name.strip(), phone.strip(), email.strip(), address.strip()))
        return cur.lastrowid

def list_active_products():
    with get_connection() as c:
        return [dict(r) for r in c.execute(
            "SELECT product_id,product_name,purchase_price,stock_qty FROM products WHERE is_active=1 ORDER BY product_name").fetchall()]

def list_purchases():
    with get_connection() as c:
        rows = c.execute("""SELECT p.purchase_id,p.purchase_no,p.purchase_datetime,p.total_amount,p.status,
                            s.supplier_name FROM purchases p LEFT JOIN suppliers s ON s.supplier_id=p.supplier_id
                            ORDER BY p.purchase_id DESC""").fetchall()
        return [dict(r) for r in rows]

def create_purchase(supplier_id, items):
    if not items:
        raise ValueError("A purchase must contain at least one item.")
    clean = []
    for item in items:
        qty, cost, pid = int(item["quantity"]), float(item["unit_cost"]), int(item["product_id"])
        if qty <= 0 or cost < 0:
            raise ValueError("Quantity must be positive and unit cost cannot be negative.")
        clean.append((pid, qty, cost))
    total = sum(qty * cost for _, qty, cost in clean)
    with get_connection() as c:
        if not c.execute("SELECT 1 FROM suppliers WHERE supplier_id=?", (supplier_id,)).fetchone():
            raise ValueError("Selected supplier does not exist.")
        purchase_no = "PUR-" + datetime.now().strftime("%Y%m%d%H%M%S%f")
        cur = c.execute("""INSERT INTO purchases(supplier_id,purchase_no,purchase_datetime,total_amount,status)
                           VALUES(?,?,CURRENT_TIMESTAMP,?,'RECEIVED')""", (supplier_id, purchase_no, total))
        purchase_id = cur.lastrowid
        for pid, qty, cost in clean:
            if not c.execute("SELECT 1 FROM products WHERE product_id=? AND is_active=1", (pid,)).fetchone():
                raise ValueError(f"Product ID {pid} is unavailable.")
            line = qty * cost
            c.execute("""INSERT INTO purchase_items(purchase_id,product_id,quantity,unit_cost,line_total)
                         VALUES(?,?,?,?,?)""", (purchase_id, pid, qty, cost, line))
            c.execute("""UPDATE products SET stock_qty=stock_qty+?,purchase_price=?,
                         updated_at=CURRENT_TIMESTAMP WHERE product_id=?""", (qty, cost, pid))
            c.execute("""INSERT INTO stock_movements(product_id,movement_type,quantity,reference_type,reference_id,notes)
                         VALUES(?,'PURCHASE_IN',?,'PURCHASE',?,?)""", (pid, qty, purchase_id, f"Purchase {purchase_no}"))
        return purchase_id, purchase_no, total
