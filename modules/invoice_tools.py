import tkinter as tk
from tkinter import ttk, messagebox
from services.invoice_service import get_invoice_settings, save_invoice_settings, generate_barcode
from services.product_service import list_products

class InvoiceToolsFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        ttk.Label(self, text="Invoice & Barcode Tools", font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(self, text="Configure your store details for invoices and generate printable product barcode images.").pack(anchor="w", pady=(3, 14))
        form = ttk.LabelFrame(self, text="Business details on invoice", padding=12); form.pack(fill="x", pady=(0, 14))
        self.vars = {k: tk.StringVar(value=v) for k, v in get_invoice_settings().items()}
        fields = [("business_name", "Business name"), ("business_address", "Address"), ("business_phone", "Phone"), ("business_gstin", "GSTIN (optional)")]
        for i, (key, label) in enumerate(fields):
            r, c = divmod(i, 2); cell = ttk.Frame(form); cell.grid(row=r, column=c, sticky="ew", padx=6, pady=5)
            ttk.Label(cell, text=label).pack(anchor="w"); ttk.Entry(cell, textvariable=self.vars[key], width=42).pack(fill="x")
            form.columnconfigure(c, weight=1)
        ttk.Button(form, text="Save Invoice Details", command=self.save).grid(row=2, column=0, sticky="w", padx=6, pady=8)
        barcode_box = ttk.LabelFrame(self, text="Product barcode label", padding=12); barcode_box.pack(fill="x")
        self.products = list_products()
        self.product_var = tk.StringVar()
        self.lookup = {f"{p['product_name']} (Barcode: {p.get('barcode') or 'not set'})": p for p in self.products}
        ttk.Label(barcode_box, text="Select product:").pack(anchor="w")
        self.combo = ttk.Combobox(barcode_box, textvariable=self.product_var, values=list(self.lookup), state="readonly", width=65)
        self.combo.pack(anchor="w", pady=6)
        ttk.Button(barcode_box, text="Generate Barcode PNG", command=self.make_barcode).pack(anchor="w")
        ttk.Label(barcode_box, text="Note: USB barcode scanners that type a code and press Enter are supported in POS. This tool creates Code 128 barcode images for products with a saved barcode.", wraplength=850).pack(anchor="w", pady=10)
    def save(self):
        try:
            save_invoice_settings({k:v.get() for k,v in self.vars.items()})
            messagebox.showinfo("Saved", "Invoice business details saved successfully.")
        except Exception as exc: messagebox.showerror("Save failed", str(exc))
    def make_barcode(self):
        item = self.lookup.get(self.product_var.get())
        if not item: messagebox.showwarning("Select product", "Choose a product first."); return
        try:
            path = generate_barcode(item['product_name'], item.get('barcode'))
            messagebox.showinfo("Barcode generated", f"Barcode image saved at:\n{path}")
        except Exception as exc: messagebox.showerror("Barcode failed", str(exc))
