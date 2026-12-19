
from sqlalchemy import String, Integer, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class Product(Base):
    __tablename__ = "products"

    product_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )
    barcode: Mapped[str | None] = mapped_column(
        String(100), nullable=True, unique=True
    )
    sku: Mapped[str | None] = mapped_column(
        String(100), nullable=True, unique=True
    )
    product_name: Mapped[str] = mapped_column(
        String(200), nullable=False
    )
    category: Mapped[str] = mapped_column(
        String(100), default="General"
    )
    unit: Mapped[str] = mapped_column(
        String(30), default="pcs"
    )
    purchase_price: Mapped[float] = mapped_column(
        Float, default=0
    )
    selling_price: Mapped[float] = mapped_column(
        Float, default=0
    )
    stock_qty: Mapped[int] = mapped_column(
        Integer, default=0
    )
    reorder_level: Mapped[int] = mapped_column(
        Integer, default=5
    )
    is_active: Mapped[int] = mapped_column(
        Integer, default=1
    )

    sale_items: Mapped[list["SaleItem"]] = relationship(
        back_populates="product"
    )


class Sale(Base):
    __tablename__ = "sales"

    sale_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )
    invoice_no: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    sale_datetime: Mapped[str] = mapped_column(
        String(40), nullable=False
    )
    subtotal: Mapped[float] = mapped_column(Float, default=0)
    discount_amount: Mapped[float] = mapped_column(Float, default=0)
    tax_amount: Mapped[float] = mapped_column(Float, default=0)
    grand_total: Mapped[float] = mapped_column(Float, default=0)
    payment_method: Mapped[str] = mapped_column(
        String(30), default="Cash"
    )
    status: Mapped[str] = mapped_column(
        String(30), default="COMPLETED"
    )
    gst_rate: Mapped[float] = mapped_column(Float, default=0)
    customer_name: Mapped[str] = mapped_column(
        String(200), default=""
    )
    customer_phone: Mapped[str] = mapped_column(
        String(50), default=""
    )

    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale",
        cascade="all, delete-orphan"
    )


class SaleItem(Base):
    __tablename__ = "sale_items"

    sale_item_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )
    sale_id: Mapped[int] = mapped_column(
        ForeignKey("sales.sale_id"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.product_id"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    purchase_price_snapshot: Mapped[float] = mapped_column(
        Float, default=0
    )
    line_total: Mapped[float] = mapped_column(Float, nullable=False)

    sale: Mapped["Sale"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship(
        back_populates="sale_items"
    )
