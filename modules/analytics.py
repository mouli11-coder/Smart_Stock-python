import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from services.analytics_service import (
    sales_summary, daily_sales, top_products, payment_breakdown,
    sales_history, export_sales_csv,
)

BG = "#f4f6fb"


class AnalyticsFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        ttk.Label(self, text="Sales Analytics & Reports",
                  font=("Segoe UI", 21, "bold")).pack(anchor="w")
        ttk.Label(self, text="Understand revenue, product performance and payment trends.").pack(
            anchor="w", pady=(3, 12))

        filters = ttk.Frame(self)
        filters.pack(fill="x", pady=(0, 12))
        today = date.today()
        month_start = today.replace(day=1)
        ttk.Label(filters, text="From (YYYY-MM-DD)").pack(side="left")
        self.start_var = tk.StringVar(value=month_start.isoformat())
        ttk.Entry(filters, textvariable=self.start_var, width=13).pack(side="left", padx=(6, 14))
        ttk.Label(filters, text="To (YYYY-MM-DD)").pack(side="left")
        self.end_var = tk.StringVar(value=today.isoformat())
        ttk.Entry(filters, textvariable=self.end_var, width=13).pack(side="left", padx=6)
        ttk.Button(filters, text="Refresh Report", command=self.refresh).pack(side="left", padx=10)
        ttk.Button(filters, text="Export Sales CSV", command=self.export_csv).pack(side="left")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)
        self.overview_tab = ttk.Frame(self.notebook, padding=12)
        self.daily_tab = ttk.Frame(self.notebook, padding=12)
        self.products_tab = ttk.Frame(self.notebook, padding=12)
        self.history_tab = ttk.Frame(self.notebook, padding=12)
        self.notebook.add(self.overview_tab, text="Overview")
        self.notebook.add(self.daily_tab, text="Daily Sales")
        self.notebook.add(self.products_tab, text="Top Products")
        self.notebook.add(self.history_tab, text="Sales History")
        self._build_tables()
        self.refresh()

    def _tree(self, parent, columns, headings, widths=None):
        wrapper = ttk.Frame(parent)
        wrapper.pack(fill="both", expand=True)
        tree = ttk.Treeview(wrapper, columns=columns, show="headings", height=13)
        for i, (column, heading) in enumerate(zip(columns, headings)):
            tree.heading(column, text=heading)
            tree.column(column, width=(widths[i] if widths else 150), anchor="center")
        scroll = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        return tree

    def _build_tables(self):
        self.kpi_frame = tk.Frame(self.overview_tab, bg=BG)
        self.kpi_frame.pack(fill="x", pady=(0, 18))
        ttk.Label(self.overview_tab, text="Payment Method Breakdown",
                  font=("Segoe UI", 13, "bold")).pack(anchor="w", pady=(4, 8))
        self.payment_tree = self._tree(self.overview_tab,
            ("method", "transactions", "amount"),
            ("Payment Method", "Transactions", "Total Amount"), (220, 180, 220))
        ttk.Label(self.daily_tab, text="Revenue grouped by sale date",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        self.daily_fig = Figure(figsize=(8, 2.7), dpi=100)
        self.daily_ax = self.daily_fig.add_subplot(111)
        self.daily_canvas = FigureCanvasTkAgg(self.daily_fig, master=self.daily_tab)
        self.daily_canvas.get_tk_widget().pack(fill="x", pady=(0, 8))
        self.daily_tree = self._tree(self.daily_tab,
            ("day", "count", "revenue"), ("Date", "Number of Sales", "Revenue (₹)"))
        ttk.Label(self.products_tab, text="Products ranked by quantity sold",
                  font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        self.products_fig = Figure(figsize=(9, 3.2), dpi=100)
        self.products_ax = self.products_fig.add_subplot(121)
        self.profit_ax = self.products_fig.add_subplot(122)
        self.products_canvas = FigureCanvasTkAgg(self.products_fig, master=self.products_tab)
        self.products_canvas.get_tk_widget().pack(fill="x", pady=(0, 8))
        self.products_tree = self._tree(self.products_tab,
            ("product", "units", "revenue", "profit"),
            ("Product", "Units Sold", "Revenue (₹)", "Estimated Profit (₹)"),
            (260, 130, 180, 200))
        self.history_tree = self._tree(self.history_tab,
            ("invoice", "date", "payment", "subtotal", "discount", "total", "status"),
            ("Invoice No.", "Date & Time", "Payment", "Subtotal", "Discount", "Total", "Status"),
            (190, 175, 100, 110, 100, 110, 100))

    def _period(self):
        return self.start_var.get().strip(), self.end_var.get().strip()

    def refresh(self):
        try:
            start, end = self._period()
            summary = sales_summary(start, end)
            daily = daily_sales(start, end)
            products = top_products(start, end)
            payments = payment_breakdown(start, end)
            history = sales_history(start, end)
        except Exception as exc:
            messagebox.showerror("Report Error", str(exc), parent=self)
            return

        for widget in self.kpi_frame.winfo_children():
            widget.destroy()
        cards = [
            ("Total Revenue", f"₹{summary['revenue']:,.2f}"),
            ("Total Sales", str(summary["sale_count"])),
            ("Units Sold", str(summary["units"])),
            ("Estimated Profit", f"₹{summary['estimated_profit']:,.2f}"),
        ]
        for index, (label, value) in enumerate(cards):
            card = tk.Frame(self.kpi_frame, bg="white", padx=14, pady=12,
                            highlightbackground="#dbe2ea", highlightthickness=1)
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 9))
            self.kpi_frame.grid_columnconfigure(index, weight=1)
            tk.Label(card, text=label, bg="white", fg="#64748b",
                     font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(card, text=value, bg="white", fg="#172554",
                     font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(6, 0))
        self._fill(self.payment_tree, [
            (r["payment_method"], r["transactions"], f"₹{r['amount']:,.2f}") for r in payments])
        self._fill(self.daily_tree, [
            (r["sale_day"], r["sale_count"], f"₹{r['revenue']:,.2f}") for r in daily])
        self._draw_daily_chart(daily)
        self._fill(self.products_tree, [
            (r["product_name"], r["units_sold"], f"₹{r['revenue']:,.2f}",
             f"₹{r['estimated_profit']:,.2f}") for r in products])
        self._draw_products_chart(products)
        self._fill(self.history_tree, [
            (r["invoice_no"], r["sale_datetime"], r["payment_method"],
             f"₹{r['subtotal']:,.2f}", f"₹{r['discount_amount']:,.2f}",
             f"₹{r['grand_total']:,.2f}", r["status"]) for r in history])

    @staticmethod
    def _fill(tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=row)

    def _draw_daily_chart(self, rows):
        self.daily_ax.clear()
        if rows:
            self.daily_ax.plot([r["sale_day"] for r in rows], [r["revenue"] for r in rows], marker="o", label="Revenue (₹)")
            self.daily_ax.set_ylabel("Revenue (₹)"); self.daily_ax.tick_params(axis="x", rotation=35)
            self.daily_ax.grid(True, alpha=0.25); self.daily_ax.legend()
        else:
            self.daily_ax.text(0.5, 0.5, "No completed sales in this date range", ha="center", va="center", transform=self.daily_ax.transAxes)
            self.daily_ax.set_xticks([]); self.daily_ax.set_yticks([])
        self.daily_ax.set_title("Daily revenue trend"); self.daily_fig.tight_layout(); self.daily_canvas.draw_idle()

    def _draw_products_chart(self, rows):
        self.products_ax.clear(); self.profit_ax.clear()
        selected = rows[:8]
        if selected:
            names = [r["product_name"] for r in selected][::-1]
            units = [r["units_sold"] for r in selected][::-1]
            profits = [r["estimated_profit"] for r in selected][::-1]
            self.products_ax.barh(names, units)
            self.products_ax.set_xlabel("Units sold"); self.products_ax.grid(axis="x", alpha=0.2)
            self.profit_ax.barh(names, profits)
            self.profit_ax.set_xlabel("Estimated profit (₹)"); self.profit_ax.grid(axis="x", alpha=0.2)
        else:
            for axis in (self.products_ax, self.profit_ax):
                axis.text(0.5, 0.5, "No product sales in this date range", ha="center", va="center", transform=axis.transAxes)
                axis.set_xticks([]); axis.set_yticks([])
        self.products_ax.set_title("Top products by units sold")
        self.profit_ax.set_title("Estimated profit by product")
        self.products_fig.tight_layout(); self.products_canvas.draw_idle()

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            parent=self, title="Save Sales Report", defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")], initialfile="smartstock_sales_report.csv")
        if not path:
            return
        try:
            count = export_sales_csv(*self._period(), path)
            messagebox.showinfo("Export Complete", f"Exported {count} sales records.", parent=self)
        except Exception as exc:
            messagebox.showerror("Export Error", str(exc), parent=self)
