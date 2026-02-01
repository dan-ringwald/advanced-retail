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


class ActivityTab:
    def __init__(self, parent, period_start, period_end):
        self.parent = parent
        self.period_start = period_start
        self.period_end = period_end

        # Create frame for this tab
        self.frame = ttk.Frame(parent, padding="10")

        # Data containers
        self.silae_data = None
        self.combo_data = None
        self.pennylane_data = None
        self.shopify_data = None
        self.activity_data = {}
        self.totals = {}

        # Selected activity
        self.selected_activity = tk.StringVar()

        # Initialize UI
        self._create_ui()

        # Load data
        self._load_data()

    def _create_ui(self):
        """Create the UI components"""
        # Title
        title = ttk.Label(
            self.frame,
            text="Activity Analysis - P&L by Activity",
            font=("Arial", 14, "bold"),
        )
        title.grid(row=0, column=0, columnspan=2, pady=10, sticky=tk.W)

        # Activity selection
        selection_frame = ttk.Frame(self.frame)
        selection_frame.grid(
            row=1, column=0, columnspan=2, pady=10, sticky=(tk.W, tk.E)
        )

        ttk.Label(selection_frame, text="Select Activity:", font=("Arial", 11)).grid(
            row=0, column=0, padx=5
        )
        self.activity_combo = ttk.Combobox(
            selection_frame,
            textvariable=self.selected_activity,
            state="readonly",
            width=30,
        )
        self.activity_combo.grid(row=0, column=1, padx=5)
        self.activity_combo.bind("<<ComboboxSelected>>", self._on_activity_selected)

        # Main content area (scrollable)
        content_frame = ttk.Frame(self.frame)
        content_frame.grid(
            row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S)
        )
        self.frame.rowconfigure(2, weight=1)
        self.frame.columnconfigure(0, weight=1)

        # Canvas for scrolling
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

            # Build activity data
            self._build_activity_data()

            # Populate activity list
            activities = sorted(self.activity_data.keys())
            self.activity_combo["values"] = activities
            if activities:
                self.activity_combo.current(0)
                self._on_activity_selected()

        except Exception as e:
            error_label = ttk.Label(
                self.scrollable_frame, text=f"Error loading data: {e}", foreground="red"
            )
            error_label.grid(row=0, column=0, pady=20)

    def _build_activity_data(self):
        """Build P&L data by activity"""
        # Get revenues by activity
        pl_revenues = self.pennylane_data["revenues_by_activity"]

        # Add Shopify revenues (Retail Sales)
        shopify_summary = self.shopify_data["summary"].iloc[0]

        # Initialize activities
        for activity in ["Retail Management", "Retail Sales", "Consulting"]:
            self.activity_data[activity] = {
                "revenue_ht": 0,
                "revenue_ttc": 0,
                "tva": 0,
                "cogs_hr": 0,
                "cogs_products": 0,
                "total_cogs": 0,
                "allocated_ga": 0,
                "gross_margin": 0,
                "gross_margin_pct": 0,
            }

        # Add PennyLane revenues
        for _, row in pl_revenues.iterrows():
            activity = row["activity"]
            if activity in self.activity_data:
                self.activity_data[activity]["revenue_ht"] += row["amount_ht"]
                self.activity_data[activity]["revenue_ttc"] += row["amount_ttc"]
                self.activity_data[activity]["tva"] += row["tva"]

        # Add Shopify revenues to Retail Sales
        self.activity_data["Retail Sales"]["revenue_ht"] += shopify_summary[
            "revenue_ht"
        ]
        self.activity_data["Retail Sales"]["revenue_ttc"] += shopify_summary[
            "revenue_ttc"
        ]
        self.activity_data["Retail Sales"]["tva"] += shopify_summary["tax"]
        self.activity_data["Retail Sales"]["cogs_products"] = shopify_summary["cogs_ht"]

        # Calculate HR COGS by activity using Combo hours * hourly wages
        salaries = self.silae_data["summary"]
        combo_by_brand = self.combo_data["by_brand"]

        # Create hourly wage lookup using Combo employee names as keys
        hourly_wages = {}
        for _, combo_emp in self.combo_data["employee_summary"].iterrows():
            combo_name = combo_emp["employee"]
            total_hours = combo_emp["total_hours"]

            # Find matching Silae employee
            for _, silae_emp in salaries.iterrows():
                # Use simple name matching - check if key parts are present
                silae_parts = set(silae_emp["employee_name"].upper().split())
                combo_parts = set(combo_name.upper().split())

                if (
                    len(silae_parts.intersection(combo_parts)) >= 2
                ):  # At least 2 name parts match
                    if total_hours > 0:
                        hourly_wages[combo_name] = silae_emp["total_cost"] / total_hours
                    break
        # CONSULTING: Patrice Lataillade full salary
        patrice = salaries[salaries["matricule"] == "00687"]
        if not patrice.empty:
            self.activity_data["Consulting"]["cogs_hr"] = patrice["total_cost"].iloc[0]

        # RETAIL SALES: TISS and Wellness employees (hours * hourly wage)

        retail_sales_brands = combo_by_brand[
            combo_by_brand["activity"] == "Retail Sales"
        ]

        for _, row in retail_sales_brands.iterrows():
            emp = row["employee"]
            hours = row["hours"]
            if emp in hourly_wages:
                print(emp)
                self.activity_data["Retail Sales"]["cogs_hr"] += (
                    hours * hourly_wages[emp]
                )

        # RETAIL MANAGEMENT - Siege employees (for G&A)
        siege_brands = combo_by_brand[combo_by_brand["brand_name"] == "Siège"]
        ga_siege_cost = 0

        for _, row in siege_brands.iterrows():
            emp = row["employee"]
            # Exclude Patrice
            if "00687" not in emp and emp in hourly_wages:
                hours = row["hours"]
                ga_siege_cost += hours * hourly_wages[emp]

        # Rent for G&A
        ga_rent = 6700

        # Total G&A allocated to Retail Management
        total_ga = ga_siege_cost + ga_rent
        self.activity_data["Retail Management"]["allocated_ga"] = total_ga

        # RETAIL MANAGEMENT: Regular management employees (hours * hourly wage)
        # Exclude TISS, Wellness, Siège brands
        management_brands = combo_by_brand[
            combo_by_brand["activity"] == "Retail Management"
        ]

        for _, row in management_brands.iterrows():
            emp = row["employee"]
            hours = row["hours"]
            # Exclude Patrice
            if "00687" not in emp and emp in hourly_wages:
                self.activity_data["Retail Management"]["cogs_hr"] += (
                    hours * hourly_wages[emp]
                )

        # Calculate total COGS and margins
        for activity, data in self.activity_data.items():
            data["total_cogs"] = data["cogs_hr"] + data["cogs_products"]
            data["gross_margin"] = (
                data["revenue_ht"] - data["total_cogs"] - data["allocated_ga"]
            )
            if data["revenue_ht"] > 0:
                data["gross_margin_pct"] = (
                    data["gross_margin"] / data["revenue_ht"] * 100
                )

        # Calculate totals
        self.totals["revenue_ht"] = sum(
            d["revenue_ht"] for d in self.activity_data.values()
        )
        self.totals["gross_margin"] = sum(
            d["gross_margin"] for d in self.activity_data.values()
        )

    def _on_activity_selected(self, event=None):
        """Handle activity selection"""
        # Clear previous content
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        activity = self.selected_activity.get()
        if not activity or activity not in self.activity_data:
            return

        data = self.activity_data[activity]

        # P&L section
        pnl_frame = ttk.LabelFrame(
            self.scrollable_frame, text=f"📊 P&L - {activity}", padding="10"
        )
        pnl_frame.grid(row=0, column=0, pady=10, sticky=(tk.W, tk.E))

        row = 0

        # Revenues
        ttk.Label(pnl_frame, text="REVENUES", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(0, 5), columnspan=2
        )
        row += 1

        ttk.Label(pnl_frame, text=f"Revenue HT:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['revenue_ht']:,.2f}").grid(
            row=row, column=1, sticky=tk.E, padx=20
        )
        row += 1

        ttk.Label(pnl_frame, text=f"TVA:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['tva']:,.2f}").grid(
            row=row, column=1, sticky=tk.E, padx=20
        )
        row += 1

        ttk.Label(pnl_frame, text=f"Revenue TTC:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(
            pnl_frame, text=f"€{data['revenue_ttc']:,.2f}", font=("Arial", 10, "bold")
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        # COGS
        ttk.Separator(pnl_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10
        )
        row += 1

        ttk.Label(pnl_frame, text="COSTS", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(0, 5), columnspan=2
        )
        row += 1

        # Show product costs if applicable (Retail Sales)
        if data["cogs_products"] > 0:
            ttk.Label(
                pnl_frame, text=f"  Cost of Goods Sold:", font=("Arial", 10)
            ).grid(row=row, column=0, sticky=tk.W, padx=(20, 0))
            ttk.Label(
                pnl_frame, text=f"€{data['cogs_products']:,.2f}", foreground="red"
            ).grid(row=row, column=1, sticky=tk.E, padx=20)
            row += 1

        # HR costs
        ttk.Label(pnl_frame, text=f"  HR Costs:", font=("Arial", 10)).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['cogs_hr']:,.2f}", foreground="red").grid(
            row=row, column=1, sticky=tk.E, padx=20
        )
        row += 1

        ttk.Label(pnl_frame, text="Total Costs:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(5, 0)
        )
        ttk.Label(
            pnl_frame,
            text=f"€{data['total_cogs']:,.2f}",
            font=("Arial", 10, "bold"),
            foreground="red",
        ).grid(row=row, column=1, sticky=tk.E, padx=20, pady=(5, 0))
        row += 1

        # Allocated G&A (only for Retail Management)
        if data["allocated_ga"] > 0:
            ttk.Separator(pnl_frame, orient="horizontal").grid(
                row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10
            )
            row += 1

            ttk.Label(pnl_frame, text="ALLOCATED G&A", font=("Arial", 11, "bold")).grid(
                row=row, column=0, sticky=tk.W, pady=(0, 5), columnspan=2
            )
            row += 1

            ttk.Label(pnl_frame, text=f"  Siège Employees:", font=("Arial", 10)).grid(
                row=row, column=0, sticky=tk.W, padx=(20, 0)
            )
            ga_siege = data["allocated_ga"] - 6700  # Subtract rent
            ttk.Label(pnl_frame, text=f"€{ga_siege:,.2f}", foreground="red").grid(
                row=row, column=1, sticky=tk.E, padx=20
            )
            row += 1

            ttk.Label(
                pnl_frame, text=f"  Rent (Office + Showroom):", font=("Arial", 10)
            ).grid(row=row, column=0, sticky=tk.W, padx=(20, 0))
            ttk.Label(pnl_frame, text=f"€6,700.00", foreground="red").grid(
                row=row, column=1, sticky=tk.E, padx=20
            )
            row += 1

            ttk.Label(
                pnl_frame, text="Total Allocated G&A:", font=("Arial", 10, "bold")
            ).grid(row=row, column=0, sticky=tk.W, pady=(5, 0))
            ttk.Label(
                pnl_frame,
                text=f"€{data['allocated_ga']:,.2f}",
                font=("Arial", 10, "bold"),
                foreground="red",
            ).grid(row=row, column=1, sticky=tk.E, padx=20, pady=(5, 0))
            row += 1

        # Gross Margin
        ttk.Separator(pnl_frame, orient="horizontal").grid(
            row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10
        )
        row += 1

        ttk.Label(pnl_frame, text="GROSS MARGIN", font=("Arial", 11, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=(0, 5), columnspan=2
        )
        row += 1

        ttk.Label(pnl_frame, text=f"Gross Margin:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(
            pnl_frame,
            text=f"€{data['gross_margin']:,.2f}",
            font=("Arial", 10, "bold"),
            foreground="green",
        ).grid(row=row, column=1, sticky=tk.E, padx=20)
        row += 1

        ttk.Label(pnl_frame, text=f"Gross Margin %:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(
            pnl_frame,
            text=f"{data['gross_margin_pct']:.1f}%",
            font=("Arial", 10, "bold"),
            foreground="green",
        ).grid(row=row, column=1, sticky=tk.E, padx=20)

        # Relative metrics
        metrics_frame = ttk.LabelFrame(
            self.scrollable_frame, text="📈 Relative Metrics", padding="10"
        )
        metrics_frame.grid(row=1, column=0, pady=10, sticky=(tk.W, tk.E))

        pct_revenue = (
            (data["revenue_ht"] / self.totals["revenue_ht"] * 100)
            if self.totals["revenue_ht"] > 0
            else 0
        )
        pct_margin = (
            (data["gross_margin"] / self.totals["gross_margin"] * 100)
            if self.totals["gross_margin"] > 0
            else 0
        )

        ttk.Label(metrics_frame, text=f"% of Total Revenue:", font=("Arial", 10)).grid(
            row=0, column=0, sticky=tk.W
        )
        ttk.Label(metrics_frame, text=f"{pct_revenue:.1f}%").grid(
            row=0, column=1, sticky=tk.E, padx=20
        )

        ttk.Label(metrics_frame, text=f"% of Total Margin:", font=("Arial", 10)).grid(
            row=1, column=0, sticky=tk.W
        )
        ttk.Label(metrics_frame, text=f"{pct_margin:.1f}%").grid(
            row=1, column=1, sticky=tk.E, padx=20
        )
