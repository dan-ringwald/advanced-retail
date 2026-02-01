# advanced_retail/tabs/overall_tab.py
import tkinter as tk
from tkinter import ttk

import pandas as pd

from advanced_retail.loaders import (
    apply_all_corrections,
    load_combo_data,
    load_pennylane_data,
    load_shopify_data,
    load_silae_data,
)


class OverallTab:
    def __init__(self, parent, period_start, period_end):
        self.parent = parent
        self.period_start = period_start
        self.period_end = period_end

        self.frame = ttk.Frame(parent, padding="10")

        self.silae_data = None
        self.combo_data = None
        self.pennylane_data = None
        self.shopify_data = None
        self.pnl_data = {}

        self._create_ui()
        self._load_data()

    def _create_ui(self):
        """Create the UI components"""
        title = ttk.Label(
            self.frame,
            text="Overall FP&A - Consolidated P&L",
            font=("Arial", 14, "bold"),
        )
        title.grid(row=0, column=0, pady=10, sticky=tk.W)

        # Scrollable content
        content_frame = ttk.Frame(self.frame)
        content_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        self.frame.rowconfigure(1, weight=1)
        self.frame.columnconfigure(0, weight=1)

        canvas = tk.Canvas(content_frame)
        scrollbar = ttk.Scrollbar(
            content_frame, orient="vertical", command=canvas.yview
        )
        self.scrollable_frame = ttk.Frame(canvas)

        self.scrollable_frame.bind(
            "<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        content_frame.rowconfigure(0, weight=1)
        content_frame.columnconfigure(0, weight=1)

    def _load_data(self):
        """Load data from all sources"""
        try:
            self.silae_data, self.combo_data, self.pennylane_data, self.shopify_data = (
                apply_all_corrections(
                    load_silae_data(),
                    load_combo_data(),
                    load_pennylane_data(),
                    load_shopify_data(),
                )
            )

            self._calculate_pnl()
            self._render_pnl()

        except Exception as e:
            error_label = ttk.Label(
                self.scrollable_frame, text=f"Error loading data: {e}", foreground="red"
            )
            error_label.grid(row=0, column=0, pady=20)

    def _calculate_pnl(self):
        """Calculate consolidated P&L"""
        # REVENUES
        # From PennyLane
        pl_revenues = self.pennylane_data["revenues_by_activity"]
        pennylane_revenue_ht = pl_revenues["amount_ht"].sum()
        pennylane_revenue_ttc = pl_revenues["amount_ttc"].sum()
        pennylane_tva = pl_revenues["tva"].sum()

        # From Shopify
        shopify_summary = self.shopify_data["summary"].iloc[0]
        shopify_revenue_ht = shopify_summary["revenue_ht"]
        shopify_revenue_ttc = shopify_summary["revenue_ttc"]
        shopify_tva = shopify_summary["tax"]

        total_revenue_ht = pennylane_revenue_ht + shopify_revenue_ht
        total_revenue_ttc = pennylane_revenue_ttc + shopify_revenue_ttc
        total_tva = pennylane_tva + shopify_tva

        # COSTS
        # HR costs from Silae (exclude Siège employees for now)
        total_hr_cost = self.silae_data["summary"]["total_cost"].sum()

        # Identify Siège employees from Combo
        siege_hours = self.combo_data["by_activity"][
            self.combo_data["by_activity"]["activity"] == "Headquarters"
        ]["hours"].sum()
        total_hours = self.combo_data["employee_summary"]["total_hours"].sum()

        # Siège employees cost (for G&A)
        siege_cost = (
            (siege_hours / total_hours * total_hr_cost) if total_hours > 0 else 0
        )

        # Costs = HR costs for revenue-generating activities + Shopify COGS
        costs_hr = total_hr_cost - siege_cost
        costs_shopify = shopify_summary["cogs_ht"]
        total_costs = costs_hr + costs_shopify

        # GROSS MARGIN
        gross_margin = total_revenue_ht - total_costs
        gross_margin_pct = (
            (gross_margin / total_revenue_ht * 100) if total_revenue_ht > 0 else 0
        )

        # G&A
        # Siege employees
        ga_siege_employees = siege_cost

        # Rent (6700/month as per documentation)
        ga_rent = 6700

        # Software costs (estimate - could be added from expenses)
        ga_software = 0  # TODO: Extract from expenses if available

        total_ga = ga_siege_employees + ga_rent + ga_software

        # EBITDA
        ebitda = gross_margin - total_ga
        ebitda_pct = (ebitda / total_revenue_ht * 100) if total_revenue_ht > 0 else 0

        # Store results
        self.pnl_data = {
            "revenue_ht": total_revenue_ht,
            "revenue_ttc": total_revenue_ttc,
            "tva": total_tva,
            "costs_hr": costs_hr,
            "costs_shopify": costs_shopify,
            "total_costs": total_costs,
            "gross_margin": gross_margin,
            "gross_margin_pct": gross_margin_pct,
            "ga_siege_employees": ga_siege_employees,
            "ga_rent": ga_rent,
            "ga_software": ga_software,
            "total_ga": total_ga,
            "ebitda": ebitda,
            "ebitda_pct": ebitda_pct,
        }

    def _render_pnl(self):
        """Render the P&L statement"""
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        data = self.pnl_data

        # Main P&L frame
        pnl_frame = ttk.LabelFrame(
            self.scrollable_frame, text="📊 Profit & Loss Statement", padding="15"
        )
        pnl_frame.grid(row=0, column=0, pady=10, sticky=(tk.W, tk.E))

        row = 0

        # REVENUES
        ttk.Label(pnl_frame, text="REVENUES", font=("Arial", 12, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(0, 10), columnspan=2
        )
        row += 1

        ttk.Label(pnl_frame, text="Revenue (HT):", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W
        )
        ttk.Label(
            pnl_frame, text=f"€{data['revenue_ht']:,.2f}", font=("Arial", 11, "bold")
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        ttk.Label(pnl_frame, text="  TVA:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['tva']:,.2f}").grid(
            row=row, column=1, sticky=tk.E, padx=20
        )
        row += 1

        ttk.Label(pnl_frame, text="Revenue (TTC):", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['revenue_ttc']:,.2f}").grid(
            row=row, column=1, sticky=tk.E, padx=20
        )
        row += 1

        # COSTS
        ttk.Separator(pnl_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=15
        )
        row += 1

        ttk.Label(pnl_frame, text="COSTS", font=("Arial", 12, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(0, 10), columnspan=2
        )
        row += 1

        ttk.Label(
            pnl_frame, text="  HR Costs (Store employees):", font=("Arial", 10)
        ).grid(row=row, column=0, sticky=tk.W, padx=(20, 0))
        ttk.Label(pnl_frame, text=f"€{data['costs_hr']:,.2f}", foreground="red").grid(
            row=row, column=1, sticky=tk.E, padx=20
        )
        row += 1

        ttk.Label(
            pnl_frame, text="  Product Costs (Shopify):", font=("Arial", 10)
        ).grid(row=row, column=0, sticky=tk.W, padx=(20, 0))
        ttk.Label(
            pnl_frame, text=f"€{data['costs_shopify']:,.2f}", foreground="red"
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        ttk.Label(pnl_frame, text="Total Costs:", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(5, 0)
        )
        ttk.Label(
            pnl_frame,
            text=f"€{data['total_costs']:,.2f}",
            font=("Arial", 11, "bold"),
            foreground="red",
        ).grid(row=row, column=1, sticky=tk.E, padx=20, pady=(5, 0))
        row += 1

        # GROSS MARGIN
        ttk.Separator(pnl_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=15
        )
        row += 1

        ttk.Label(pnl_frame, text="GROSS MARGIN", font=("Arial", 12, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(0, 10), columnspan=2
        )
        row += 1

        ttk.Label(pnl_frame, text="Gross Margin:", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W
        )
        ttk.Label(
            pnl_frame,
            text=f"€{data['gross_margin']:,.2f}",
            font=("Arial", 11, "bold"),
            foreground="green",
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        ttk.Label(pnl_frame, text="Gross Margin %:", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W
        )
        ttk.Label(
            pnl_frame,
            text=f"{data['gross_margin_pct']:.1f}%",
            font=("Arial", 11, "bold"),
            foreground="green",
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        # G&A
        ttk.Separator(pnl_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=15
        )
        row += 1

        ttk.Label(
            pnl_frame, text="GENERAL & ADMINISTRATIVE", font=("Arial", 12, "bold")
        ).grid(row=row, column=0, sticky=tk.W, pady=(0, 10), columnspan=2)
        row += 1

        ttk.Label(pnl_frame, text="  Siège Employees:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(
            pnl_frame, text=f"€{data['ga_siege_employees']:,.2f}", foreground="red"
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        ttk.Label(
            pnl_frame, text="  Rent (Office + Showroom):", font=("Arial", 10)
        ).grid(row=row, column=0, sticky=tk.W, padx=(20, 0))
        ttk.Label(pnl_frame, text=f"€{data['ga_rent']:,.2f}", foreground="red").grid(
            row=row, column=1, sticky=tk.E, padx=20
        )
        row += 1

        ttk.Label(pnl_frame, text="Total G&A:", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(5, 0)
        )
        ttk.Label(
            pnl_frame,
            text=f"€{data['total_ga']:,.2f}",
            font=("Arial", 11, "bold"),
            foreground="red",
        ).grid(row=row, column=1, sticky=tk.E, padx=20, pady=(5, 0))
        row += 1

        # EBITDA
        ttk.Separator(pnl_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=15
        )
        row += 1

        ttk.Label(pnl_frame, text="EBITDA", font=("Arial", 12, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(0, 10), columnspan=2
        )
        row += 1

        ttk.Label(pnl_frame, text="EBITDA:", font=("Arial", 12, "bold")).grid(
            row=row, column=0, sticky=tk.W
        )
        ebitda_color = "green" if data["ebitda"] >= 0 else "red"
        ttk.Label(
            pnl_frame,
            text=f"€{data['ebitda']:,.2f}",
            font=("Arial", 12, "bold"),
            foreground=ebitda_color,
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        ttk.Label(pnl_frame, text="EBITDA %:", font=("Arial", 12, "bold")).grid(
            row=row, column=0, sticky=tk.W
        )
        ttk.Label(
            pnl_frame,
            text=f"{data['ebitda_pct']:.1f}%",
            font=("Arial", 12, "bold"),
            foreground=ebitda_color,
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
