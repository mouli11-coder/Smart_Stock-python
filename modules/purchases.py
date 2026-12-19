
import tkinter as tk
from tkinter import ttk, messagebox
from services.purchase_service import (
    list_suppliers, add_supplier, list_active_products, create_purchase,
    list_purchases
)

class PurchasesFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="#f4f6fb")
        self.supplier_map = {}
        self.product_map = {}
        self.cart = []
        self._build()
        self.refresh_all()

    def _build(self):
        tk.Label(self, text="Supplier & Purchase Management", bg="#f4f6fb",
                 fg="#14213d", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(self, text="Manage suppliers, record incoming stock and review purchase history.",
                 bg="#f4f6fb", fg="#667085", font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 14))

        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True)
        self.supplier_tab = tk.Frame(tabs, bg="white", padx=16, pady=14)
        self.purchase_tab = tk.Frame(tabs, bg="white", padx=16, pady=14)
        self.history_tab = tk.Frame(tabs, bg="white", padx=16, pady=14)
        tabs.add(self.supplier_tab, text="Suppliers")
        tabs.add(self.purchase_tab, text="New Purchase")
        tabs.add(self.history_tab, text="Purchase History")
        self._build_suppliers()
        self._build_purchase()
        self._build_history()

    def _build_suppliers(self):
        f = self.supplier_tab
        tk.Label(f, text="Add Supplier", bg="white", fg="#14213d",
                 font=("Segoe UI", 15, "bold")).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0,12))
        self.s_name = tk.StringVar()
        self.s_phone = tk.StringVar()
        self.s_email = tk.StringVar()
        self.s_address = tk.StringVar()
        fields = [("Supplier name", self.s_name), ("Phone", self.s_phone),
                  ("Email", self.s_email), ("Address", self.s_address)]
        for i,(label,var) in enumerate(fields):
            tk.Label(f, text=label, bg="white", fg="#344054").grid(row=1+i//2, column=(i%2)*2, sticky="w", padx=(0,8), pady=7)
            ttk.Entry(f, textvariable=var, width=32).grid(row=1+i//2, column=(i%2)*2+1, sticky="ew", padx=(0,18), pady=7)
        ttk.Button(f, text="Save Supplier", command=self.save_supplier).grid(row=3, column=0, sticky="w", pady=10)
        tk.Label(f, text="Saved suppliers", bg="white", fg="#14213d",
                 font=("Segoe UI", 13, "bold")).grid(row=4, column=0, columnspan=4, sticky="w", pady=(14,7))
        self.supplier_tree = ttk.Treeview(f, columns=("name","phone","email","address"), show="headings", height=12)
        for col,title,width in [("name","Supplier",190),("phone","Phone",130),("email","Email",190),("address","Address",260)]:
            self.supplier_tree.heading(col,text=title); self.supplier_tree.column(col,width=width)
        self.supplier_tree.grid(row=5,column=0,columnspan=4,sticky="nsew")
        f.grid_columnconfigure(1,weight=1); f.grid_columnconfigure(3,weight=1); f.grid_rowconfigure(5,weight=1)

    def _build_purchase(self):
        f = self.purchase_tab
        tk.Label(f, text="Record a Purchase", bg="white", fg="#14213d",
                 font=("Segoe UI", 15, "bold")).grid(row=0,column=0,columnspan=4,sticky="w",pady=(0,12))
        tk.Label(f,text="Supplier",bg="white").grid(row=1,column=0,sticky="w",pady=6)
        self.supplier_var=tk.StringVar()
        self.supplier_combo=ttk.Combobox(f,textvariable=self.supplier_var,state="readonly",width=38)
        self.supplier_combo.grid(row=1,column=1,sticky="w",padx=8,pady=6)
        tk.Label(f,text="Product",bg="white").grid(row=2,column=0,sticky="w",pady=6)
        self.product_var=tk.StringVar()
        self.product_combo=ttk.Combobox(f,textvariable=self.product_var,state="readonly",width=38)
        self.product_combo.grid(row=2,column=1,sticky="w",padx=8,pady=6)
        tk.Label(f,text="Quantity",bg="white").grid(row=3,column=0,sticky="w",pady=6)
        self.qty_var=tk.StringVar(value="1")
        ttk.Entry(f,textvariable=self.qty_var,width=15).grid(row=3,column=1,sticky="w",padx=8,pady=6)
        tk.Label(f,text="Unit purchase cost (₹)",bg="white").grid(row=4,column=0,sticky="w",pady=6)
        self.cost_var=tk.StringVar(value="0")
        ttk.Entry(f,textvariable=self.cost_var,width=15).grid(row=4,column=1,sticky="w",padx=8,pady=6)
        ttk.Button(f,text="Add to Purchase List",command=self.add_to_cart).grid(row=5,column=1,sticky="w",padx=8,pady=10)
        self.cart_tree=ttk.Treeview(f,columns=("product","qty","cost","total"),show="headings",height=8)
        for col,title,width in [("product","Product",250),("qty","Quantity",100),("cost","Unit cost",120),("total","Line total",140)]:
            self.cart_tree.heading(col,text=title); self.cart_tree.column(col,width=width)
        self.cart_tree.grid(row=6,column=0,columnspan=4,sticky="nsew",pady=8)
        self.total_label=tk.Label(f,text="Purchase total: ₹0.00",bg="white",fg="#087443",font=("Segoe UI",14,"bold"))
        self.total_label.grid(row=7,column=0,sticky="w",pady=8)
        ttk.Button(f,text="Remove Selected",command=self.remove_cart_item).grid(row=7,column=1,sticky="w")
        ttk.Button(f,text="Save Purchase & Update Stock",command=self.save_purchase).grid(row=7,column=2,sticky="w")
        f.grid_columnconfigure(3,weight=1); f.grid_rowconfigure(6,weight=1)

    def _build_history(self):
        f=self.history_tab
        tk.Label(f,text="Purchase History",bg="white",fg="#14213d",
                 font=("Segoe UI",15,"bold")).pack(anchor="w",pady=(0,10))
        self.history_tree=ttk.Treeview(f,columns=("number","date","supplier","total","status"),show="headings")
        for col,title,width in [("number","Purchase No.",150),("date","Date & Time",180),("supplier","Supplier",220),("total","Total (₹)",130),("status","Status",120)]:
            self.history_tree.heading(col,text=title); self.history_tree.column(col,width=width)
        self.history_tree.pack(fill="both",expand=True)

    def refresh_all(self):
        suppliers=list_suppliers()
        self.supplier_map={f'{s["supplier_name"]} (ID {s["supplier_id"]})':s["supplier_id"] for s in suppliers}
        self.supplier_combo["values"]=list(self.supplier_map)
        self.supplier_tree.delete(*self.supplier_tree.get_children())
        for s in suppliers:
            self.supplier_tree.insert("", "end", values=(s["supplier_name"],s.get("phone") or "",s.get("email") or "",s.get("address") or ""))
        products=list_active_products()
        self.product_map={f'{p["product_name"]} (ID {p["product_id"]})':p for p in products}
        self.product_combo["values"]=list(self.product_map)
        self.refresh_history()

    def save_supplier(self):
        name=self.s_name.get().strip()
        if not name:
            messagebox.showwarning("Required","Enter supplier name."); return
        try:
            add_supplier(name,self.s_phone.get().strip(),self.s_email.get().strip(),self.s_address.get().strip())
            self.s_name.set(""); self.s_phone.set(""); self.s_email.set(""); self.s_address.set("")
            self.refresh_all()
            messagebox.showinfo("Saved","Supplier added successfully.")
        except Exception as e:
            messagebox.showerror("Supplier error",str(e))

    def add_to_cart(self):
        key=self.product_var.get()
        if key not in self.product_map:
            messagebox.showwarning("Select product","Choose a product."); return
        try:
            qty=int(self.qty_var.get()); cost=float(self.cost_var.get())
            if qty<=0 or cost<0: raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid values","Quantity must be a positive whole number and cost cannot be negative."); return
        p=self.product_map[key]
        self.cart.append({"product_id":p["product_id"],"name":p["product_name"],"quantity":qty,"unit_cost":cost})
        self.render_cart()

    def render_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children())
        total=0
        for i,item in enumerate(self.cart):
            line=item["quantity"]*item["unit_cost"]; total+=line
            self.cart_tree.insert("", "end", iid=str(i), values=(item["name"],item["quantity"],f'{item["unit_cost"]:.2f}',f'{line:.2f}'))
        self.total_label.config(text=f"Purchase total: ₹{total:.2f}")

    def remove_cart_item(self):
        selected=self.cart_tree.selection()
        if not selected: return
        self.cart.pop(int(selected[0])); self.render_cart()

    def save_purchase(self):
        if not self.cart:
            messagebox.showwarning("Empty purchase","Add at least one product."); return
        supplier_key=self.supplier_var.get()
        supplier_id=self.supplier_map.get(supplier_key)
        if not supplier_id:
            messagebox.showwarning("Select supplier","Choose a supplier before saving."); return
        if not messagebox.askyesno("Confirm purchase","Save this purchase and increase stock quantities?"):
            return
        try:
            purchase_id,purchase_no,total=create_purchase(supplier_id,self.cart)
            self.cart=[]; self.render_cart(); self.refresh_all()
            messagebox.showinfo("Purchase saved",f"{purchase_no} saved successfully.\nTotal: ₹{total:.2f}\nInventory quantities have been increased.")
        except Exception as e:
            messagebox.showerror("Purchase error",str(e))

    def refresh_history(self):
        if not hasattr(self,"history_tree"): return
        self.history_tree.delete(*self.history_tree.get_children())
        for p in list_purchases():
            self.history_tree.insert("", "end", values=(p["purchase_no"],p["purchase_datetime"],p.get("supplier_name") or "—",f'{p["total_amount"]:.2f}',p["status"]))
