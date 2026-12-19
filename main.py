from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from .database import Base, engine, get_db
from . import models, schemas

Base.metadata.create_all(bind=engine)
app = FastAPI(title="SmartStock Cloud API", version="1.0.0", description="Cloud API for SmartStock retail inventory and sales.")

@app.get("/", tags=["Status"])
def home():
    return {"app": "SmartStock Cloud API", "status": "running", "docs": "/docs"}

@app.get("/health", tags=["Status"])
def health(db: Session = Depends(get_db)):
    try:
        db.execute(select(1))
        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database connection failed") from exc

@app.get("/products", response_model=list[schemas.ProductOut], tags=["Products"])
def list_products(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    limit = max(1, min(limit, 500))
    return db.scalars(select(models.Product).where(models.Product.is_active == 1).offset(skip).limit(limit)).all()

@app.post("/products", response_model=schemas.ProductOut, status_code=201, tags=["Products"])
def create_product(payload: schemas.ProductCreate, db: Session = Depends(get_db)):
    if payload.barcode and db.scalar(select(models.Product).where(models.Product.barcode == payload.barcode)):
        raise HTTPException(status_code=409, detail="Barcode already exists")
    product = models.Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@app.get("/sales", response_model=list[schemas.SaleOut], tags=["Sales"])
def list_sales(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    limit = max(1, min(limit, 500))
    return db.scalars(select(models.Sale).order_by(models.Sale.sale_id.desc()).offset(skip).limit(limit)).all()

@app.post(
    "/sales",
    response_model=schemas.SaleDetailOut,
    status_code=201,
    tags=["Sales"]
)
def create_sale(
    payload: schemas.SaleCreate,
    db: Session = Depends(get_db)
):
    try:
        # Check duplicate invoice number
        existing_sale = db.scalar(
            select(models.Sale).where(
                models.Sale.invoice_no == payload.invoice_no
            )
        )

        if existing_sale:
            raise HTTPException(
                status_code=409,
                detail="Invoice number already exists"
            )

        # Prevent duplicate products in one invoice
        product_ids = [item.product_id for item in payload.items]

        if len(product_ids) != len(set(product_ids)):
            raise HTTPException(
                status_code=400,
                detail="Do not repeat a product in the same invoice"
            )

        # Validate stock and calculate subtotal
        products = {}

        for item in payload.items:
            product = db.get(models.Product, item.product_id)

            if product is None or product.is_active != 1:
                raise HTTPException(
                    status_code=404,
                    detail=f"Product {item.product_id} not found"
                )

            if product.stock_qty < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for {product.product_name}"
                )

            products[item.product_id] = product

        calculated_subtotal = sum(
            item.quantity * item.unit_price
            for item in payload.items
        )

        calculated_total = (
            calculated_subtotal
            - payload.discount_amount
            + payload.tax_amount
        )

        if payload.discount_amount > calculated_subtotal:
            raise HTTPException(
                status_code=400,
                detail="Discount cannot exceed subtotal"
            )

        if abs(calculated_subtotal - payload.subtotal) > 0.01:
            raise HTTPException(
                status_code=400,
                detail="Subtotal does not match sale items"
            )

        if abs(calculated_total - payload.grand_total) > 0.01:
            raise HTTPException(
                status_code=400,
                detail="Grand total calculation is incorrect"
            )

        # Create invoice
        sale = models.Sale(
            invoice_no=payload.invoice_no,
            sale_datetime=payload.sale_datetime,
            subtotal=calculated_subtotal,
            discount_amount=payload.discount_amount,
            tax_amount=payload.tax_amount,
            grand_total=calculated_total,
            payment_method=payload.payment_method,
            gst_rate=payload.gst_rate,
            customer_name=payload.customer_name,
            customer_phone=payload.customer_phone,
            status="COMPLETED"
        )

        db.add(sale)
        db.flush()

        # Save invoice items and reduce stock
        for item in payload.items:
            product = products[item.product_id]

            sale_item = models.SaleItem(
                sale_id=sale.sale_id,
                product_id=product.product_id,
                quantity=item.quantity,
                unit_price=item.unit_price,
                purchase_price_snapshot=product.purchase_price,
                line_total=item.quantity * item.unit_price
            )

            db.add(sale_item)

            product.stock_qty -= item.quantity

        db.commit()
        db.refresh(sale)

        return sale

    except Exception:
        db.rollback()
        raise

@app.get("/summary", tags=["Reports"])
def summary(db: Session = Depends(get_db)):
    products = db.scalar(select(func.count()).select_from(models.Product)) or 0
    sales_count = db.scalar(select(func.count()).select_from(models.Sale)) or 0
    revenue = db.scalar(select(func.coalesce(func.sum(models.Sale.grand_total), 0))) or 0
    return {"products": products, "sales_count": sales_count, "total_revenue": round(float(revenue), 2)}

@app.put("/products/{product_id}", response_model=schemas.ProductOut, tags=["Products"])
def update_product(
    product_id: int,
    payload: schemas.ProductUpdate,
    db: Session = Depends(get_db)
):
    product = db.get(models.Product, product_id)

    if product is None or product.is_active != 1:
        raise HTTPException(status_code=404, detail="Product not found")

    updates = payload.model_dump(exclude_unset=True, exclude_none=True)

    if not updates:
        raise HTTPException(status_code=400, detail="No product fields provided")

    for field in ["barcode", "sku"]:
        value = updates.get(field)
        if value and value != getattr(product, field):
            existing = db.scalar(
                select(models.Product).where(getattr(models.Product, field) == value)
            )
            if existing:
                raise HTTPException(status_code=409, detail=f"{field} already exists")

    for field, value in updates.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return product

@app.delete("/products/{product_id}", tags=["Products"])
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(models.Product, product_id)

    if product is None or product.is_active != 1:
        raise HTTPException(status_code=404, detail="Product not found")

    product.is_active = 0
    db.commit()

    return {"message": "Product deactivated successfully", "product_id": product_id}
