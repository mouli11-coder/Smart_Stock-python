import tkinter as tk
from tkinter import ttk
from services.product_service import dashboard_summary, list_products

class DashboardFrame(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent)
        ttk.Label(self,text="Business Dashboard",font=("Segoe UI",21,"bold")).pack(anchor="w")
        ttk.Label(self,text="Retail inventory overview").pack(anchor="w",pady=(3,18))
        s=dashboard_summary()
        row=tk.Frame(self,bg="#f4f6fb"); row.pack(fill="x")
        cards=[("Active Products",s["count"]),("Units in Stock",s["units"]),
               ("Inventory Cost Value",f"₹{s['value']:,.2f}"),("Low Stock Items",s["low"])]
        for i,(label,value) in enumerate(cards):
            box=tk.Frame(row,bg="white",highlightbackground="#dbe2ea",highlightthickness=1,padx=14,pady=14)
            box.grid(row=0,column=i,sticky="nsew",padx=(0,9))
            row.grid_columnconfigure(i,weight=1)
            tk.Label(box,text=label,bg="white",fg="#64748b").pack(anchor="w")
            tk.Label(box,text=str(value),bg="white",fg="#172554",font=("Segoe UI",18,"bold")).pack(anchor="w",pady=(7,0))
        ttk.Label(self,text="Products requiring attention",font=("Segoe UI",13,"bold")).pack(anchor="w",pady=(28,9))
        tree=ttk.Treeview(self,columns=("product","stock","reorder"),show="headings",height=10)
        for col,title in [("product","Product"),("stock","Current stock"),("reorder","Reorder level")]:
            tree.heading(col,text=title); tree.column(col,width=190)
        tree.pack(fill="both",expand=True)
        for p in list_products():
            if p["stock_qty"]<=p["reorder_level"]:
                tree.insert("","end",values=(p["product_name"],p["stock_qty"],p["reorder_level"]))
