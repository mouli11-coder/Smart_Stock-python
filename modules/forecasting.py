import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from services.forecast_service import (
    list_forecast_products, forecast_product, inventory_recommendations,
)


class ForecastingFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        ttk.Label(self, text="Demand Forecasting & Inventory Intelligence",
                  font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(self, text="Explore sales history, forecast demand and plan stock replenishment.").pack(
            anchor="w", pady=(3, 12))
        controls = ttk.LabelFrame(self, text="Forecast settings", padding=10)
        controls.pack(fill="x", pady=(0, 10))
        ttk.Label(controls, text="Product").grid(row=0, column=0, sticky="w")
        self.product_var = tk.StringVar()
        self.products = list_forecast_products()
        self.product_map = {p["product_name"]: p["product_id"] for p in self.products}
        self.product_combo = ttk.Combobox(controls, textvariable=self.product_var,
            values=list(self.product_map), state="readonly", width=24)
        self.product_combo.grid(row=0, column=1, padx=(6, 14), sticky="w")
        if self.products: self.product_combo.current(0)
        ttk.Label(controls, text="Forecast days").grid(row=0, column=2, sticky="w")
        self.horizon_var = tk.StringVar(value="7")
        ttk.Combobox(controls, textvariable=self.horizon_var, values=("7", "14", "30"),
                     state="readonly", width=7).grid(row=0, column=3, padx=6)
        ttk.Label(controls, text="Supplier lead time (days)").grid(row=0, column=4, sticky="w")
        self.lead_var = tk.StringVar(value="7")
        ttk.Entry(controls, textvariable=self.lead_var, width=7).grid(row=0, column=5, padx=6)
        ttk.Button(controls, text="Generate Forecast", command=self.generate).grid(row=0, column=6, padx=(8, 0))
        self.result = tk.Frame(self, bg="#f4f6fb")
        self.result.pack(fill="x", pady=8)
        self.message = ttk.Label(self, text="Select a product and generate a forecast.", wraplength=1000)
        self.message.pack(anchor="w", pady=(0, 5))
        self.chart_frame = ttk.Frame(self)
        self.chart_frame.pack(fill="x", expand=False, pady=(0, 8))
        self.figure = Figure(figsize=(9, 3.0), dpi=100)
        self.axis = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.chart_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self._empty_chart()
        ttk.Label(self, text="Stock Reorder Recommendations", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(5, 6))
        wrapper = ttk.Frame(self); wrapper.pack(fill="both", expand=True)
        cols = ("product", "stock", "avg", "target", "reorder")
        self.tree = ttk.Treeview(wrapper, columns=cols, show="headings", height=7)
        headings = ("Product", "Current Stock", "Avg. Daily Demand", "Target Stock", "Suggested Order")
        widths = (240, 120, 160, 130, 150)
        for col, heading, width in zip(cols, headings, widths):
            self.tree.heading(col, text=heading); self.tree.column(col, width=width, anchor="center")
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True); scroll.pack(side="right", fill="y")
        ttk.Button(self, text="Refresh Reorder Recommendations", command=self.refresh_recommendations).pack(anchor="e", pady=7)
        self.refresh_recommendations()

    def _empty_chart(self):
        self.axis.clear(); self.axis.set_title("Sales history vs demand forecast")
        self.axis.text(0.5, 0.5, "Generate a forecast. Record completed POS sales to see meaningful trends.",
                       ha="center", va="center", transform=self.axis.transAxes, color="#64748b")
        self.axis.set_xticks([]); self.axis.set_yticks([]); self.figure.tight_layout(); self.canvas.draw_idle()

    def generate(self):
        name = self.product_var.get()
        if name not in self.product_map:
            messagebox.showwarning("Select Product", "Please select a product first.", parent=self); return
        try:
            horizon = int(self.horizon_var.get()); lead = int(self.lead_var.get())
            data = forecast_product(self.product_map[name], horizon, 60, lead)
        except Exception as exc:
            messagebox.showerror("Forecast Error", str(exc), parent=self); return
        for widget in self.result.winfo_children(): widget.destroy()
        cards = [("Current Stock", f"{data['stock_qty']} units"),
                 ("Average Daily Demand", f"{data['average_daily']:.2f} units"),
                 (f"Expected Demand ({horizon} days)", f"{data['expected_demand']:.1f} units"),
                 ("Suggested Order", f"{data['reorder_qty']} units")]
        for index, (label, value) in enumerate(cards):
            card = tk.Frame(self.result, bg="white", padx=12, pady=9, highlightbackground="#dbe2ea", highlightthickness=1)
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 8)); self.result.grid_columnconfigure(index, weight=1)
            tk.Label(card, text=label, bg="white", fg="#64748b", font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(card, text=value, bg="white", fg="#172554", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(5, 0))
        if data["has_sales_history"]:
            self.message.config(text=f"Model: {data['model_name']}. Based on {data['history_units']} units across the last 60 calendar days. ML is used only when enough sales history is available; otherwise a moving-average baseline is shown.")
        else:
            self.message.config(text="No completed sales were found in the last 60 days. The forecast uses a zero-demand baseline and is not a reliable demand estimate. Record POS sales to build history.")
        self._draw_forecast(data)
        self.refresh_recommendations()

    def _draw_forecast(self, data):
        self.axis.clear()
        hist = data["history"]
        x_hist = list(range(len(hist)))
        y_hist = [row["units"] for row in hist]
        x_future = list(range(len(hist), len(hist) + len(data["predictions"])))
        self.axis.plot(x_hist, y_hist, marker=".", linewidth=1.5, label="Actual daily units")
        self.axis.plot(x_future, data["predictions"], marker="o", linestyle="--", linewidth=2, label="Forecast units")
        self.axis.axvline(len(hist)-0.5, linestyle=":", linewidth=1)
        self.axis.set_title(f"{data['product_name']} – actual demand and forecast")
        self.axis.set_xlabel("Days (history followed by forecast)"); self.axis.set_ylabel("Units sold")
        self.axis.grid(True, alpha=0.25); self.axis.legend(loc="upper left")
        self.figure.tight_layout(); self.canvas.draw_idle()

    def refresh_recommendations(self):
        try: rows = inventory_recommendations(int(self.lead_var.get()))
        except Exception as exc:
            messagebox.showerror("Recommendation Error", str(exc), parent=self); return
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            self.tree.insert("", "end", values=(row["product_name"], row["stock_qty"], f"{row['average_daily']:.2f}", row["reorder_target"], row["reorder_qty"]))
