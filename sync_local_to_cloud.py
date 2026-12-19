
"""Sync local SmartStock SQLite data to the configured API database."""

import sqlite3
from sqlalchemy import select

from config import DB_PATH
from cloud_api.database import SessionLocal, Base, engine
from cloud_api.models import Product, Sale, SaleItem


def sync_data():
    Base.metadata.create_all(bind=engine)

    source = sqlite3.connect(DB_PATH)
    source.row_factory = sqlite3.Row
    db = SessionLocal()

    try:
        # 1. Copy products
        product_rows = source.execute(
            "SELECT * FROM products"
        ).fetchall()

        for row in product_rows:
            data = dict(row)

            if db.get(Product, data["product_id"]) is None:
                allowed = {
                    k: data[k]
                    for k in Product.__table__.columns.keys()
                    if k in data
                }
                db.add(Product(**allowed))

        db.flush()

        # 2. Copy sales
        sale_rows = source.execute(
            "SELECT * FROM sales"
        ).fetchall()

        for row in sale_rows:
            data = dict(row)

            if db.get(Sale, data["sale_id"]) is None:
                allowed = {
                    k: data[k]
                    for k in Sale.__table__.columns.keys()
                    if k in data
                }
                db.add(Sale(**allowed))

        db.flush()

        # 3. Copy individual sale items
        item_rows = source.execute(
            "SELECT * FROM sale_items"
        ).fetchall()

        for row in item_rows:
            data = dict(row)

            if db.get(SaleItem, data["sale_item_id"]) is None:
                allowed = {
                    k: data[k]
                    for k in SaleItem.__table__.columns.keys()
                    if k in data
                }
                db.add(SaleItem(**allowed))

        db.commit()

        print("Synchronization completed successfully!")
        print("Products copied:", len(product_rows))
        print("Sales copied:", len(sale_rows))
        print("Sale items copied:", len(item_rows))

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()
        source.close()


if __name__ == "__main__":
    sync_data()
