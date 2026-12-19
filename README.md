# SmartStock Starter

## Included in this first version
- Tkinter desktop window and sidebar
- SQLite database created automatically
- Demo products: Milk Bikis, Good Day, Parle-G, Marigold
- Dashboard inventory summary and low-stock list
- Product add, search, update and deactivate

## Setup (Windows PowerShell)
```powershell
cd E:\SmartStock
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```
If activation is blocked:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Database file: `data/database/smartstock.db`

This is a local starter, not yet a production POS. Billing, barcode scanning, GST invoices, cloud sync, ML forecasting and multi-user login are planned next stages. Demo barcode values are not real product identifiers.

## Module 3: Sales & Billing (POS)

The POS screen supports product search by name, barcode or SKU, adding items to a cart, changing quantities, Cash/UPI/Card payment selection, optional discount, atomic sale saving, stock reduction, stock movement logging, and a basic PDF invoice in `data/exports`.

Run with `python main.py`. Open **Sales & Billing (POS)** from the left navigation. A USB barcode scanner that behaves like a keyboard can type a barcode into the search field and press Enter.

Note: This is a development invoice, not a verified GST-compliant tax invoice. GST configuration and statutory invoice fields must be reviewed before commercial use. The POS currently applies no GST.


## Module 4 – Supplier & Purchase Management

Use **Suppliers & Purchases** in the left menu. Add a supplier in the Suppliers tab, then record incoming products in New Purchase. Saving a purchase creates purchase and purchase-item records, increases product stock, updates the latest purchase cost, and writes stock movement entries in one SQLite transaction. Purchase History lists saved purchases.

## Module 5 – Sales Analytics & Reports

Open **Sales Analytics & Reports** from the sidebar. Choose a start and end date in `YYYY-MM-DD` format and select **Refresh Report**.

The module displays total revenue, completed sale count, units sold, estimated gross profit, daily sales, top-selling products, payment-method totals and invoice history. **Export Sales CSV** saves the filtered invoice history as a CSV file that can be opened in Excel.

Estimated profit uses the purchase-price snapshot saved on each POS sale line. It is an estimate before operating expenses, and older sale rows with a zero purchase-price snapshot may show an incomplete profit figure.

## Module 6 – Demand Forecasting & Inventory Intelligence
- Adds a transparent 30-calendar-day average-demand baseline for individual products.
- Estimates expected units over a selected 7, 14 or 30-day horizon.
- Calculates suggested replenishment quantity using average daily demand, supplier lead time and the product reorder level.
- Adds a stock recommendation table for active products.

This is a baseline statistical method, not a trained machine-learning model. It needs completed sales history; zero-history products display a warning and should not be treated as having reliable zero demand. Forecasts are estimates, not automatic purchase orders.


## Module 7 – Visual Analytics & Machine-Learning Forecasting
- Adds Matplotlib charts to Daily Sales, Top Products and Demand Forecasting.
- Adds a Random Forest demand model when at least 30 calendar days and 10 sales days are available.
- Falls back to a transparent moving-average baseline when history is insufficient.
- Forecasts are estimates, not guarantees; review stock and supplier lead times before ordering.


## Module 8 – Invoice & Barcode Tools
- POS accepts customer name/phone and a configurable GST percentage for each sale. The entered rate and tax amount are saved with the sale and printed on the PDF invoice. Default GST is 0%; configure only the rate applicable to your business after checking tax requirements. This is a software feature, not a GST compliance certification.
- Configure business name, address, phone and optional GSTIN under Invoice & Barcode Tools.
- Generate Code 128 barcode PNG labels for products that have a barcode saved. USB keyboard-wedge scanners continue to work in the POS search field.
- Existing databases are upgraded automatically with backward-compatible sales columns. Back up the database before upgrading.


## Module 10
See `README_Module10.md` for the FastAPI cloud API and PostgreSQL setup. The desktop application continues to use local SQLite.
