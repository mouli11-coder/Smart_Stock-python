from pydantic import BaseModel, ConfigDict, Field

class ProductCreate(BaseModel):
    barcode: str | None = None
    sku: str | None = None
    product_name: str = Field(min_length=1, max_length=200)
    category: str = "General"
    unit: str = "pcs"
    purchase_price: float = Field(default=0, ge=0)
    selling_price: float = Field(default=0, ge=0)
    stock_qty: int = Field(default=0, ge=0)
    reorder_level: int = Field(default=5, ge=0)

class ProductOut(ProductCreate):
    product_id: int
    is_active: int
    model_config = ConfigDict(from_attributes=True)

class SaleOut(BaseModel):
    sale_id: int
    invoice_no: str
    sale_datetime: str
    subtotal: float
    discount_amount: float
    tax_amount: float
    grand_total: float
    payment_method: str
    status: str
    model_config = ConfigDict(from_attributes=True)
    
class ProductUpdate(BaseModel):
    barcode: str | None = None
    sku: str | None = None
    product_name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = None
    unit: str | None = None
    purchase_price: float | None = Field(default=None, ge=0)
    selling_price: float | None = Field(default=None, ge=0)
    stock_qty: int | None = Field(default=None, ge=0)
    reorder_level: int | None = Field(default=None, ge=0)

class SaleItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)
    unit_price: float = Field(ge=0)


class SaleCreate(BaseModel):
    invoice_no: str
    sale_datetime: str
    subtotal: float = Field(ge=0)
    discount_amount: float = Field(default=0, ge=0)
    tax_amount: float = Field(default=0, ge=0)
    grand_total: float = Field(ge=0)
    payment_method: str = "Cash"
    gst_rate: float = Field(default=0, ge=0)
    customer_name: str = ""
    customer_phone: str = ""
    items: list[SaleItemCreate] = Field(min_length=1)


class SaleItemOut(BaseModel):
    sale_item_id: int
    product_id: int
    quantity: int
    unit_price: float
    purchase_price_snapshot: float
    line_total: float

    model_config = ConfigDict(from_attributes=True)


class SaleDetailOut(SaleOut):
    gst_rate: float
    customer_name: str
    customer_phone: str
    items: list[SaleItemOut]

    model_config = ConfigDict(from_attributes=True)
