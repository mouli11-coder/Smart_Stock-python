import tkinter as tk
from tkinter import ttk, messagebox
from services.product_service import list_products,add_product,update_product,deactivate_product

class ProductsFrame(ttk.Frame):
    def __init__(self,parent):
        super().__init__(parent); self.selected_id=None; self.vars={}
        ttk.Label(self,text="Products & Inventory",font=("Segoe UI",21,"bold")).pack(anchor="w")
        ttk.Label(self,text="Add, search, update and deactivate products").pack(anchor="w",pady=(3,14))
        form=ttk.LabelFrame(self,text="Product details",padding=10); form.pack(fill="x",pady=(0,12))
        fields=[("product_name","Product name"),("barcode","Barcode"),("sku","SKU"),
        ("category","Category"),("unit","Unit"),("purchase_price","Purchase price"),
        ("selling_price","Selling price"),("stock_qty","Stock quantity"),("reorder_level","Reorder level")]
        for i,(key,label) in enumerate(fields):
            r,col=divmod(i,3); cell=ttk.Frame(form); cell.grid(row=r,column=col,sticky="ew",padx=5,pady=4)
            ttk.Label(cell,text=label).pack(anchor="w")
            self.vars[key]=tk.StringVar()
            ttk.Entry(cell,textvariable=self.vars[key],width=25).pack(fill="x")
            form.grid_columnconfigure(col,weight=1)
        actions=ttk.Frame(form); actions.grid(row=3,column=0,columnspan=3,sticky="w",pady=7)
        for label,cmd in [("Add",self.add),("Update",self.update),("Clear",self.clear),("Deactivate",self.deactivate)]:
            ttk.Button(actions,text=label,command=cmd).pack(side="left",padx=4)
        search=ttk.Frame(self); search.pack(fill="x",pady=7)
        ttk.Label(search,text="Search:").pack(side="left")
        self.search_var=tk.StringVar()
        ent=ttk.Entry(search,textvariable=self.search_var,width=32); ent.pack(side="left",padx=7)
        ent.bind("<KeyRelease>",lambda e:self.refresh())
        ttk.Button(search,text="Refresh",command=self.refresh).pack(side="left")
        cols=("id","name","barcode","sku","category","buy","sell","stock","reorder")
        self.tree=ttk.Treeview(self,columns=cols,show="headings")
        for c,t,w in [("id","ID",40),("name","Product",145),("barcode","Barcode",115),
        ("sku","SKU",75),("category","Category",90),("buy","Purchase ₹",85),
        ("sell","Selling ₹",85),("stock","Stock",55),("reorder","Reorder",65)]:
            self.tree.heading(c,text=t); self.tree.column(c,width=w)
        self.tree.pack(fill="both",expand=True)
        self.tree.bind("<<TreeviewSelect>>",self.select_product); self.refresh()

    def read_form(self):
        d={k:v.get().strip() for k,v in self.vars.items()}
        if not d["product_name"]: raise ValueError("Product name is required.")
        for k in ("purchase_price","selling_price"):
            d[k]=float(d[k])
            if d[k]<0: raise ValueError("Prices cannot be negative.")
        for k in ("stock_qty","reorder_level"):
            d[k]=int(d[k])
            if d[k]<0: raise ValueError("Stock and reorder level cannot be negative.")
        d["category"]=d["category"] or "General"; d["unit"]=d["unit"] or "pcs"
        return d

    def add(self):
        try:
            add_product(self.read_form()); messagebox.showinfo("Success","Product added.")
            self.clear(); self.refresh()
        except Exception as e: messagebox.showerror("Add failed",str(e))

    def update(self):
        if self.selected_id is None:
            messagebox.showwarning("Select product","Select a row first."); return
        try:
            update_product(self.selected_id,self.read_form()); messagebox.showinfo("Success","Product updated.")
            self.clear(); self.refresh()
        except Exception as e: messagebox.showerror("Update failed",str(e))

    def deactivate(self):
        if self.selected_id is None:
            messagebox.showwarning("Select product","Select a row first."); return
        if messagebox.askyesno("Confirm","Deactivate selected product?"):
            deactivate_product(self.selected_id); self.clear(); self.refresh()

    def select_product(self,event=None):
        sel=self.tree.selection()
        if not sel:return
        self.selected_id=int(self.tree.item(sel[0],"values")[0])
        p=next(x for x in list_products() if x["product_id"]==self.selected_id)
        for k in self.vars:self.vars[k].set(str(p[k]))
    def clear(self):
        self.selected_id=None
        for v in self.vars.values():v.set("")
        self.vars["category"].set("General"); self.vars["unit"].set("pcs")
        self.tree.selection_remove(self.tree.selection())
    def refresh(self):
        for item in self.tree.get_children():self.tree.delete(item)
        for p in list_products(self.search_var.get()):
            self.tree.insert("","end",values=(p["product_id"],p["product_name"],p["barcode"] or "",
            p["sku"] or "",p["category"],f'{p["purchase_price"]:.2f}',f'{p["selling_price"]:.2f}',
            p["stock_qty"],p["reorder_level"]))
