import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from services.sales_service import search_sellable_products, complete_sale


class POSFrame(ttk.Frame):
    """Simple point-of-sale screen with keyboard-wedge barcode scanner support."""
    def __init__(self, parent, on_sale_completed=None):
        super().__init__(parent)
        self.cart = {}
        self.on_sale_completed = on_sale_completed
        self._build_ui()
        self.refresh_products()
        self.refresh_cart()

    def _build_ui(self):
        ttk.Label(self, text="Sales & Billing (POS)", font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(self, text="Search products, scan barcode and create a customer bill").pack(anchor="w", pady=(3, 12))

        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Product / Barcode / SKU:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(top, textvariable=self.search_var, width=38)
        self.search_entry.pack(side="left", padx=8)
        self.search_entry.bind("<KeyRelease>", lambda _e: self.refresh_products())
        self.search_entry.bind("<Return>", self.scan_or_add)
        ttk.Button(top, text="Search", command=self.refresh_products).pack(side="left")
        ttk.Button(top, text="Add selected", command=self.add_selected).pack(side="left", padx=6)

        split = ttk.Panedwindow(self, orient="horizontal")
        split.pack(fill="both", expand=True)
        left = ttk.LabelFrame(split, text="Available products", padding=8)
        right = ttk.LabelFrame(split, text="Current bill / Cart", padding=8)
        split.add(left, weight=1); split.add(right, weight=2)

        pcols = ("id", "name", "barcode", "price", "stock")
        self.product_tree = ttk.Treeview(left, columns=pcols, show="headings", height=15)
        for col, title, width in [("id", "ID", 38), ("name", "Product", 145),
                                  ("barcode", "Barcode", 105), ("price", "Price ₹", 70),
                                  ("stock", "Stock", 55)]:
            self.product_tree.heading(col, text=title); self.product_tree.column(col, width=width)
        self.product_tree.pack(fill="both", expand=True)
        self.product_tree.bind("<Double-1>", lambda _e: self.add_selected())

        ccols = ("name", "price", "qty", "total")
        self.cart_tree = ttk.Treeview(right, columns=ccols, show="headings", height=15)
        for col, title, width in [("name", "Product", 190), ("price", "Unit price ₹", 90),
                                  ("qty", "Quantity", 70), ("total", "Total ₹", 100)]:
            self.cart_tree.heading(col, text=title); self.cart_tree.column(col, width=width)
        self.cart_tree.pack(fill="both", expand=True)

        controls = ttk.Frame(right); controls.pack(fill="x", pady=7)
        ttk.Button(controls, text="Qty -", command=lambda: self.change_quantity(-1)).pack(side="left", padx=3)
        ttk.Button(controls, text="Qty +", command=lambda: self.change_quantity(1)).pack(side="left", padx=3)
        ttk.Button(controls, text="Remove item", command=self.remove_selected).pack(side="left", padx=3)
        ttk.Button(controls, text="Clear cart", command=self.clear_cart).pack(side="left", padx=3)

        bottom = ttk.Frame(right); bottom.pack(fill="x", pady=(8, 0))
        ttk.Label(bottom, text="Customer name:").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.customer_name_var = tk.StringVar()
        ttk.Entry(bottom, textvariable=self.customer_name_var, width=18).grid(row=0, column=1, sticky="w", padx=4)
        ttk.Label(bottom, text="Customer phone:").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        self.customer_phone_var = tk.StringVar()
        ttk.Entry(bottom, textvariable=self.customer_phone_var, width=16).grid(row=0, column=3, sticky="w", padx=4)
        ttk.Label(bottom, text="Payment:").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        self.payment_var = tk.StringVar(value="Cash")
        ttk.Combobox(bottom, textvariable=self.payment_var, values=("Cash", "UPI", "Card"),
                     state="readonly", width=12).grid(row=1, column=1, sticky="w", padx=4)
        ttk.Label(bottom, text="Discount ₹:").grid(row=2, column=0, sticky="w", padx=4, pady=4)
        self.discount_var = tk.StringVar(value="0")
        discount_entry = ttk.Entry(bottom, textvariable=self.discount_var, width=14)
        discount_entry.grid(row=2, column=1, sticky="w", padx=4)
        discount_entry.bind("<KeyRelease>", lambda _e: self.update_total())
        ttk.Label(bottom, text="GST rate (%):").grid(row=2, column=2, sticky="w", padx=4, pady=4)
        self.gst_var = tk.StringVar(value="0")
        gst_entry = ttk.Entry(bottom, textvariable=self.gst_var, width=10); gst_entry.grid(row=2, column=3, sticky="w", padx=4)
        gst_entry.bind("<KeyRelease>", lambda _e: self.update_total())
        self.total_label = ttk.Label(bottom, text="Grand total: ₹0.00", font=("Segoe UI", 16, "bold"))
        self.total_label.grid(row=3, column=0, columnspan=4, sticky="w", padx=4, pady=8)
        ttk.Button(bottom, text="Complete Sale & Generate Invoice", command=self.checkout).grid(
            row=4, column=0, columnspan=4, sticky="ew", padx=4, pady=5)
        bottom.columnconfigure(1, weight=1)
        ttk.Label(right, text="Tip: Most USB barcode scanners type the barcode and press Enter automatically.",
                  foreground="#52627a").pack(anchor="w", pady=(5, 0))

    def refresh_products(self):
        for row in self.product_tree.get_children(): self.product_tree.delete(row)
        for p in search_sellable_products(self.search_var.get()):
            self.product_tree.insert("", "end", values=(p["product_id"], p["product_name"],
                p["barcode"] or "", f'{p["selling_price"]:.2f}', p["stock_qty"]))

    def scan_or_add(self, _event=None):
        code = self.search_var.get().strip()
        matches = search_sellable_products(code)
        exact = [p for p in matches if code and code in (str(p["barcode"] or ""), str(p["sku"] or ""))]
        if len(exact) == 1:
            self._add_product(exact[0]["product_id"])
            self.search_var.set(""); self.refresh_products()
        elif len(matches) == 1:
            self._add_product(matches[0]["product_id"])
            self.search_var.set(""); self.refresh_products()
        else:
            self.refresh_products()
            if not matches: messagebox.showinfo("No match", "No product found for this barcode or search.")
            else: messagebox.showinfo("Select product", "More than one result. Select the correct product and click Add selected.")
        return "break"

    def add_selected(self):
        selected = self.product_tree.selection()
        if not selected:
            messagebox.showwarning("Select product", "Select a product from the available products list."); return
        self._add_product(int(self.product_tree.item(selected[0], "values")[0]))

    def _add_product(self, product_id):
        product = next((p for p in search_sellable_products("") if p["product_id"] == product_id), None)
        if not product: messagebox.showerror("Unavailable", "This product is not available."); return
        current = self.cart.get(product_id, {"product_id": product_id, "name": product["product_name"],
                                             "price": float(product["selling_price"]), "quantity": 0,
                                             "stock": int(product["stock_qty"])})
        if current["quantity"] + 1 > int(product["stock_qty"]):
            messagebox.showwarning("Insufficient stock", f"Only {product['stock_qty']} units are available."); return
        current["quantity"] += 1; current["stock"] = int(product["stock_qty"])
        self.cart[product_id] = current
        self.refresh_cart()

    def refresh_cart(self):
        for row in self.cart_tree.get_children(): self.cart_tree.delete(row)
        for pid, item in self.cart.items():
            self.cart_tree.insert("", "end", iid=str(pid), values=(item["name"], f'{item["price"]:.2f}',
                item["quantity"], f'{item["price"]*item["quantity"]:.2f}'))
        self.update_total()

    def update_total(self):
        subtotal = sum(i["price"] * i["quantity"] for i in self.cart.values())
        try: discount = max(0.0, float(self.discount_var.get() or 0))
        except ValueError: discount = 0.0
        try: gst = max(0.0, float(self.gst_var.get() or 0))
        except ValueError: gst = 0.0
        taxable = max(0, subtotal-discount); tax = taxable*gst/100
        self.total_label.config(text=f"Grand total: ₹{taxable+tax:.2f}  (Subtotal ₹{subtotal:.2f} | GST ₹{tax:.2f})")

    def change_quantity(self, change):
        selected = self.cart_tree.selection()
        if not selected: return
        pid = int(selected[0]); item = self.cart[pid]
        new_qty = item["quantity"] + change
        if new_qty <= 0: self.cart.pop(pid)
        elif new_qty > item["stock"]:
            messagebox.showwarning("Insufficient stock", f"Only {item['stock']} units are available."); return
        else: item["quantity"] = new_qty
        self.refresh_cart()

    def remove_selected(self):
        selected = self.cart_tree.selection()
        if selected: self.cart.pop(int(selected[0]), None); self.refresh_cart()

    def clear_cart(self):
        self.cart.clear(); self.discount_var.set("0"); self.refresh_cart()

    def checkout(self):
        if not self.cart:
            messagebox.showwarning("Empty cart", "Add at least one product before completing the sale."); return
        try:
            discount = float(self.discount_var.get() or 0)
            gst_rate = float(self.gst_var.get() or 0)
        except ValueError:
            messagebox.showerror("Invalid amount", "Enter valid discount and GST values."); return
        try:
            sale = complete_sale(list(self.cart.values()), self.payment_var.get(), discount, gst_rate,
                                 self.customer_name_var.get(), self.customer_phone_var.get())
        except Exception as exc:
            messagebox.showerror("Sale failed", str(exc)); self.refresh_products(); return
        pdf_path = self.create_invoice_pdf(sale)
        self.clear_cart(); self.customer_name_var.set(""); self.customer_phone_var.set(""); self.refresh_products()
        if self.on_sale_completed: self.on_sale_completed()
        messagebox.showinfo("Sale completed", f"Invoice: {sale['invoice_no']}\nTotal: ₹{sale['grand_total']:.2f}\n\nInvoice PDF: {pdf_path}")

    @staticmethod
    def create_invoice_pdf(sale):
        from config import ROOT
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from services.invoice_service import get_invoice_settings
        settings = get_invoice_settings()
        out_dir = ROOT / "data" / "exports"; out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{sale['invoice_no']}.pdf"
        pdf = canvas.Canvas(str(path), pagesize=A4)
        width, height = A4; y = height - 55
        pdf.setFont("Helvetica-Bold", 18); pdf.drawString(45, y, settings.get("business_name") or "SmartStock Retail Store"); y -= 20
        pdf.setFont("Helvetica", 9)
        for detail in (settings.get("business_address", ""), settings.get("business_phone", ""),
                       ("GSTIN: " + settings.get("business_gstin", "")) if settings.get("business_gstin") else ""):
            if detail: pdf.drawString(45, y, detail[:100]); y -= 13
        y -= 8; pdf.setFont("Helvetica-Bold", 13); pdf.drawString(45, y, "TAX INVOICE / RETAIL INVOICE"); y -= 22
        pdf.setFont("Helvetica", 10); pdf.drawString(45, y, f"Invoice: {sale['invoice_no']}"); y -= 16
        if sale.get("customer_name") or sale.get("customer_phone"):
            pdf.drawString(45, y, f"Customer: {sale.get('customer_name','')}  {sale.get('customer_phone','')}"); y -= 16
        pdf.drawString(45, y, f"Date: {datetime.now().strftime('%d-%m-%Y %I:%M %p')}"); y -= 28
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawString(45, y, "Product"); pdf.drawString(300, y, "Qty"); pdf.drawString(355, y, "Price"); pdf.drawString(445, y, "Amount")
        y -= 10; pdf.line(45, y, width-45, y); y -= 18
        pdf.setFont("Helvetica", 10)
        for item in sale["items"]:
            pdf.drawString(45, y, item["product_name"][:38]); pdf.drawRightString(335, y, str(item["quantity"]))
            pdf.drawRightString(415, y, f"{item['unit_price']:.2f}"); pdf.drawRightString(width-45, y, f"{item['line_total']:.2f}")
            y -= 18
        y -= 8; pdf.line(300, y, width-45, y); y -= 20
        pdf.drawRightString(width-45, y, f"Subtotal: Rs. {sale['subtotal']:.2f}"); y -= 18
        pdf.drawRightString(width-45, y, f"Discount: Rs. {sale['discount_amount']:.2f}"); y -= 18
        pdf.drawRightString(width-45, y, f"GST ({sale.get('gst_rate',0):g}%): Rs. {sale.get('tax_amount',0):.2f}"); y -= 18
        pdf.setFont("Helvetica-Bold", 12); pdf.drawRightString(width-45, y, f"Grand Total: Rs. {sale['grand_total']:.2f}"); y -= 22
        pdf.setFont("Helvetica", 10); pdf.drawString(45, y, f"Payment method: {sale['payment_method']}"); y -= 35
        pdf.drawCentredString(width/2, y, "Thank you for shopping with us!")
        pdf.save()
        return str(path)
