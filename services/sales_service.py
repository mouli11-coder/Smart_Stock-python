"""Sales operations for SmartStock. All stock and sale writes are atomic."""
from datetime import datetime
import secrets
from database.db_connection import get_connection


def search_sellable_products(search=""):
    term = f"%{search.strip()}%"
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT product_id, product_name, barcode, sku, selling_price, stock_qty
               FROM products
               WHERE is_active=1 AND (product_name LIKE ? OR COALESCE(barcode,'') LIKE ?
                    OR COALESCE(sku,'') LIKE ?)
               ORDER BY product_name LIMIT 100""",
            (term, term, term),
        ).fetchall()
        return [dict(row) for row in rows]


def complete_sale(cart_items, payment_method="Cash", discount_amount=0.0, gst_rate=0.0, customer_name="", customer_phone=""):
    """Save a sale, its lines and stock movements in one database transaction."""
    if not cart_items:
        raise ValueError("The cart is empty.")
    discount_amount = float(discount_amount)
    if discount_amount < 0:
        raise ValueError("Discount cannot be negative.")
    gst_rate = float(gst_rate)
    if not 0 <= gst_rate <= 100:
        raise ValueError("GST rate must be between 0 and 100.")

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")
        prepared = []
        subtotal = 0.0
        for item in cart_items:
            pid = int(item["product_id"])
            qty = int(item["quantity"])
            if qty <= 0:
                raise ValueError("Quantity must be greater than zero.")
            product = conn.execute(
                """SELECT product_id, product_name, purchase_price, selling_price, stock_qty
                   FROM products WHERE product_id=? AND is_active=1""", (pid,)
            ).fetchone()
            if product is None:
                raise ValueError("A product in the cart is no longer available.")
            if product["stock_qty"] < qty:
                raise ValueError(
                    f"Not enough stock for {product['product_name']}. Available: {product['stock_qty']}"
                )
            price = float(product["selling_price"])
            line_total = round(price * qty, 2)
            subtotal += line_total
            prepared.append((dict(product), qty, price, line_total))

        subtotal = round(subtotal, 2)
        if discount_amount > subtotal:
            raise ValueError("Discount cannot be greater than the subtotal.")
        taxable_value = round(subtotal - discount_amount, 2)
        tax_amount = round(taxable_value * gst_rate / 100, 2)
        grand_total = round(taxable_value + tax_amount, 2)
        invoice_no = "SS-" + datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2).upper()
        cur = conn.execute(
            """INSERT INTO sales(invoice_no, subtotal, discount_amount, tax_amount,
                                 grand_total, payment_method, status, gst_rate, customer_name, customer_phone)
               VALUES(?,?,?,?,?,?, 'COMPLETED',?,?,?)""",
            (invoice_no, subtotal, discount_amount, tax_amount, grand_total, payment_method,
             gst_rate, customer_name.strip(), customer_phone.strip()),
        )
        sale_id = cur.lastrowid
        invoice_items = []
        for product, qty, price, line_total in prepared:
            conn.execute(
                """INSERT INTO sale_items(sale_id, product_id, quantity, unit_price,
                                           purchase_price_snapshot, line_total)
                   VALUES(?,?,?,?,?,?)""",
                (sale_id, product["product_id"], qty, price,
                 float(product["purchase_price"]), line_total),
            )
            updated = conn.execute(
                "UPDATE products SET stock_qty=stock_qty-?, updated_at=CURRENT_TIMESTAMP "
                "WHERE product_id=? AND stock_qty>=?",
                (qty, product["product_id"], qty),
            )
            if updated.rowcount != 1:
                raise ValueError(f"Stock changed while billing {product['product_name']}. Please retry.")
            conn.execute(
                """INSERT INTO stock_movements(product_id, movement_type, quantity,
                       reference_type, reference_id, notes)
                   VALUES(?, 'SALE', ?, 'SALE', ?, ?)""",
                (product["product_id"], -qty, sale_id, invoice_no),
            )
            invoice_items.append({
                "product_name": product["product_name"], "quantity": qty,
                "unit_price": price, "line_total": line_total,
            })
        conn.commit()
        return {
            "sale_id": sale_id, "invoice_no": invoice_no, "subtotal": subtotal,
            "discount_amount": discount_amount, "taxable_value": taxable_value,
            "gst_rate": gst_rate, "tax_amount": tax_amount, "grand_total": grand_total,
            "payment_method": payment_method, "customer_name": customer_name.strip(),
            "customer_phone": customer_phone.strip(), "items": invoice_items,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
