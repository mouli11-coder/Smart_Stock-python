import tkinter as tk
from tkinter import ttk
from database.db_connection import initialize_database
from database.seed import seed_demo_data
from modules.dashboard import DashboardFrame
from modules.products import ProductsFrame
from modules.pos import POSFrame
from modules.purchases import PurchasesFrame
from modules.analytics import AnalyticsFrame
from modules.forecasting import ForecastingFrame
from modules.invoice_tools import InvoiceToolsFrame
from modules.data_backup import DataBackupFrame

class SmartStockApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SmartStock | Retail Intelligence")
        self.geometry("1150x700")
        self.minsize(950, 600)
        self.configure(bg="#f4f6fb")
        initialize_database()
        seed_demo_data()
        side = tk.Frame(self, bg="#14213d", width=215)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="SmartStock", bg="#14213d", fg="white",
                 font=("Segoe UI", 21, "bold")).pack(anchor="w", padx=18, pady=(25, 4))
        tk.Label(side, text="RETAIL INTELLIGENCE", bg="#14213d", fg="#a9b8d0",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=20, pady=(0, 25))
        self.body = tk.Frame(self, bg="#f4f6fb")
        self.body.pack(side="right", fill="both", expand=True, padx=22, pady=20)
        for label, page in [("Dashboard", "dashboard"), ("Products & Inventory", "products"), ("Sales & Billing (POS)", "pos"), ("Suppliers & Purchases", "purchases"), ("Sales Analytics & Reports", "analytics"), ("Demand Forecasting", "forecasting"), ("Invoice & Barcode Tools", "invoice_tools"), ("Data Backup & Recovery", "data_backup")]:
            tk.Button(side, text=label, anchor="w", relief="flat", bg="#223456", fg="white",
                      activebackground="#31476e", activeforeground="white", padx=16, pady=12,
                      command=lambda p=page: self.show_page(p)).pack(fill="x", padx=10, pady=4)
        self.show_page("dashboard")

    def show_page(self, page):
        for w in self.body.winfo_children():
            w.destroy()
        if page == "dashboard":
            frame = DashboardFrame(self.body)
        elif page == "products":
            frame = ProductsFrame(self.body)
        elif page == "pos":
            frame = POSFrame(self.body, on_sale_completed=lambda: None)
        elif page == "purchases":
            frame = PurchasesFrame(self.body)
        elif page == "analytics":
            frame = AnalyticsFrame(self.body)
        elif page == "forecasting":
            frame = ForecastingFrame(self.body)
        elif page == "invoice_tools":
            frame = InvoiceToolsFrame(self.body)
        else:
            frame = DataBackupFrame(self.body)
        frame.pack(fill="both", expand=True)

if __name__ == "__main__":
    SmartStockApp().mainloop()
