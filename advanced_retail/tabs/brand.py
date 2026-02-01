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


class BrandTab:
    def __init__(self, parent, period_start, period_end):
        self.parent = parent
        self.period_start = period_start
        self.period_end = period_end

        self.frame = ttk.Frame(parent, padding="10")

        self.silae_data = None
        self.combo_data = None
        self.pennylane_data = None
        self.shopify_data = None
        self.brand_data = {}
        self.totals = {}

        self.selected_brand = tk.StringVar()

        self._create_ui()
        self._load_data()

    def _create_ui(self):
        """Create the UI components"""
        title = ttk.Label(
            self.frame,
            text="Brand Analysis - P&L by Brand/Client",
            font=("Arial", 14, "bold"),
        )
        title.grid(row=0, column=0, columnspan=2, pady=10, sticky=tk.W)

        selection_frame = ttk.Frame(self.frame)
        selection_frame.grid(
            row=1, column=0, columnspan=2, pady=10, sticky=(tk.W, tk.E)
        )

        ttk.Label(selection_frame, text="Select Brand:", font=("Arial", 11)).grid(
            row=0, column=0, padx=5
        )
        self.brand_combo = ttk.Combobox(
            selection_frame,
            textvariable=self.selected_brand,
            state="readonly",
            width=40,
        )
        self.brand_combo.grid(row=0, column=1, padx=5)
        self.brand_combo.bind("<<ComboboxSelected>>", self._on_brand_selected)

        content_frame = ttk.Frame(self.frame)
        content_frame.grid(
            row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S)
        )
        self.frame.rowconfigure(2, weight=1)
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

            self._build_brand_data()

            brands = sorted(self.brand_data.keys())
            self.brand_combo["values"] = brands
            if brands:
                self.brand_combo.current(0)
                self._on_brand_selected()

        except Exception as e:
            error_label = ttk.Label(
                self.scrollable_frame, text=f"Error loading data: {e}", foreground="red"
            )
            error_label.grid(row=0, column=0, pady=20)

    def _build_brand_data(self):
        """Build P&L data by brand"""
        # Get revenues by brand from PennyLane
        pl_revenues = self.pennylane_data["revenues_by_client"]

        # Add Shopify revenues
        shopify_summary = self.shopify_data["summary"].iloc[0]

        # Initialize brands from PennyLane
        for _, row in pl_revenues.iterrows():
            brand = row["brand"]
            if brand not in self.brand_data:
                self.brand_data[brand] = {
                    "revenue_ht": 0,
                    "revenue_ttc": 0,
                    "tva": 0,
                    "cogs": 0,
                    "cogs_hr": 0,
                    "cogs_products": 0,
                    "gross_margin": 0,
                    "gross_margin_pct": 0,
                    "activities": {},
                    "locations": {},
                }

            self.brand_data[brand]["revenue_ht"] += row["amount_ht"]
            self.brand_data[brand]["revenue_ttc"] += row["amount_ttc"]
            self.brand_data[brand]["tva"] += row["tva"]

            activity = row["activity"]
            if activity not in self.brand_data[brand]["activities"]:
                self.brand_data[brand]["activities"][activity] = 0
            self.brand_data[brand]["activities"][activity] += row["amount_ht"]

        # Add Shopify brand
        tiss_brand = shopify_summary["brand"]
        if tiss_brand not in self.brand_data:
            self.brand_data[tiss_brand] = {
                "revenue_ht": 0,
                "revenue_ttc": 0,
                "tva": 0,
                "cogs": 0,
                "cogs_hr": 0,
                "cogs_products": 0,
                "gross_margin": 0,
                "gross_margin_pct": 0,
                "activities": {},
                "locations": {},
            }

        self.brand_data[tiss_brand]["revenue_ht"] += shopify_summary["revenue_ht"]
        self.brand_data[tiss_brand]["revenue_ttc"] += shopify_summary["revenue_ttc"]
        self.brand_data[tiss_brand]["tva"] += shopify_summary["tax"]
        self.brand_data[tiss_brand]["cogs_products"] += shopify_summary["cogs_ht"]
        self.brand_data[tiss_brand]["activities"]["Retail Sales"] = shopify_summary[
            "revenue_ht"
        ]
        self.brand_data[tiss_brand]["locations"]["TISS Biarritz"] = shopify_summary[
            "revenue_ht"
        ]

        # Add location breakdown from detailed revenues
        for _, row in self.pennylane_data["revenues_detailed"].iterrows():
            brand = row["brand"]
            location = row["location"]
            if brand in self.brand_data and pd.notna(location):
                if location not in self.brand_data[brand]["locations"]:
                    self.brand_data[brand]["locations"][location] = 0
                self.brand_data[brand]["locations"][location] += row["amount_ht"]

        # Create hourly wage lookup using Combo employee names
        hourly_wages = {}
        salaries = self.silae_data["summary"]
        for _, combo_emp in self.combo_data["employee_summary"].iterrows():
            combo_name = combo_emp["employee"]
            total_hours = combo_emp["total_hours"]

            # Match with Silae employee
            for _, silae_emp in salaries.iterrows():
                silae_parts = set(silae_emp["employee_name"].upper().split())
                combo_parts = set(combo_name.upper().split())

                if len(silae_parts.intersection(combo_parts)) >= 2:
                    if total_hours > 0:
                        hourly_wages[combo_name] = silae_emp["total_cost"] / total_hours
                    break

        # Create case-insensitive brand lookup
        brand_lookup = {brand.upper(): brand for brand in self.brand_data.keys()}

        # Calculate HR COGS by brand (hours * hourly wage)
        combo_by_brand = self.combo_data["by_brand"]
        for _, row in combo_by_brand.iterrows():
            combo_brand = row["brand_name"]
            if pd.notna(combo_brand) and combo_brand != "Siège":
                # Case-insensitive lookup
                matched_brand = brand_lookup.get(combo_brand.upper())
                if matched_brand:
                    emp = row["employee"]
                    hours = row["hours"]
                    if emp in hourly_wages:
                        self.brand_data[matched_brand]["cogs_hr"] += (
                            hours * hourly_wages[emp]
                        )

        # Calculate G&A allocation
        # Get total G&A (Siège employees + rent)
        siege_hours = self.combo_data["by_activity"][
            self.combo_data["by_activity"]["activity"] == "Headquarters"
        ]["hours"].sum()
        total_hours = self.combo_data["employee_summary"]["total_hours"].sum()
        total_hr_cost = self.silae_data["summary"]["total_cost"].sum()
        siege_cost = (
            (siege_hours / total_hours * total_hr_cost) if total_hours > 0 else 0
        )
        ga_rent = 6700
        total_ga = siege_cost + ga_rent

        # Calculate total Retail Management HR cost
        retail_mgmt_brands = combo_by_brand[
            combo_by_brand["activity"] == "Retail Management"
        ]
        total_retail_mgmt_hr = 0
        for _, row in retail_mgmt_brands.iterrows():
            emp = row["employee"]
            hours = row["hours"]
            if emp in hourly_wages:
                total_retail_mgmt_hr += hours * hourly_wages[emp]

        # Allocate G&A to brands with Retail Management activity
        for brand, data in self.brand_data.items():
            data["allocated_ga"] = 0
            data["ga_allocation_pct"] = 0

            # Check if brand has Retail Management activity
            if "Retail Management" in data["activities"]:
                # Calculate brand's Retail Management HR cost
                brand_retail_mgmt_hr = 0
                brand_rows = retail_mgmt_brands[
                    retail_mgmt_brands["brand_name"].str.upper() == brand.upper()
                ]
                for _, row in brand_rows.iterrows():
                    emp = row["employee"]
                    hours = row["hours"]
                    if emp in hourly_wages:
                        brand_retail_mgmt_hr += hours * hourly_wages[emp]

                if total_retail_mgmt_hr > 0:
                    data["ga_allocation_pct"] = (
                        brand_retail_mgmt_hr / total_retail_mgmt_hr * 100
                    )
                    data["allocated_ga"] = data["ga_allocation_pct"] / 100 * total_ga

        # Calculate margins
        for brand, data in self.brand_data.items():
            data["cogs"] = data["cogs_hr"] + data["cogs_products"]
            data["gross_margin"] = (
                data["revenue_ht"] - data["cogs"] - data["allocated_ga"]
            )
            data["gross_margin"] = data["revenue_ht"] - data["cogs"]
            if data["revenue_ht"] > 0:
                data["gross_margin_pct"] = (
                    data["gross_margin"] / data["revenue_ht"] * 100
                )

        # Calculate totals
        self.totals["revenue_ht"] = sum(
            d["revenue_ht"] for d in self.brand_data.values()
        )
        self.totals["gross_margin"] = sum(
            d["gross_margin"] for d in self.brand_data.values()
        )

        # Debug: Show unmatched brands
        print("\n=== BRAND MATCHING DEBUG ===")

        # PennyLane brands without Combo match
        pennylane_brands = set(brand.upper() for brand in self.brand_data.keys())
        combo_brands = set(
            row["brand_name"].upper()
            for _, row in combo_by_brand.iterrows()
            if pd.notna(row["brand_name"]) and row["brand_name"] != "Siège"
        )

        print("\nPennyLane brands without Combo counterpart:")
        for pl_brand in sorted(pennylane_brands - combo_brands):
            # Find original case
            original = [b for b in self.brand_data.keys() if b.upper() == pl_brand][0]
            revenue = self.brand_data[original]["revenue_ht"]
            print(f"  {original}: €{revenue:,.2f}")

        print("\nCombo brands without PennyLane counterpart:")
        for combo_brand_upper in sorted(combo_brands - pennylane_brands):
            # Find original case and total hours
            combo_rows = combo_by_brand[
                combo_by_brand["brand_name"].str.upper() == combo_brand_upper
            ]
            original = combo_rows.iloc[0]["brand_name"]
            total_hours = combo_rows["hours"].sum()
            print(f"  {original}: {total_hours:.1f}h")

        print("=== END DEBUG ===\n")

    def _on_brand_selected(self, event=None):
        """Handle brand selection"""
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        brand = self.selected_brand.get()
        if not brand or brand not in self.brand_data:
            return

        data = self.brand_data[brand]

        # P&L section
        pnl_frame = ttk.LabelFrame(
            self.scrollable_frame, text=f"📊 P&L - {brand}", padding="10"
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
            text=f"€{data['cogs']:,.2f}",
            font=("Arial", 10, "bold"),
            foreground="red",
        ).grid(row=row, column=1, sticky=tk.E, padx=20, pady=(5, 0))
        row += 1

        # Allocated G&A (if applicable)
        if data["allocated_ga"] > 0:
            ttk.Separator(pnl_frame, orient="horizontal").grid(
                row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10
            )
            row += 1

            ttk.Label(pnl_frame, text="ALLOCATED G&A", font=("Arial", 11, "bold")).grid(
                row=row, column=0, sticky=tk.W, pady=(0, 5), columnspan=2
            )
            row += 1

            ttk.Label(pnl_frame, text=f"  Allocation %:", font=("Arial", 10)).grid(
                row=row, column=0, sticky=tk.W, padx=(20, 0)
            )
            ttk.Label(pnl_frame, text=f"{data['ga_allocation_pct']:.1f}%").grid(
                row=row, column=1, sticky=tk.E, padx=20
            )
            row += 1

            ttk.Label(pnl_frame, text=f"  G&A Cost:", font=("Arial", 10)).grid(
                row=row, column=0, sticky=tk.W, padx=(20, 0)
            )
            ttk.Label(
                pnl_frame, text=f"€{data['allocated_ga']:,.2f}", foreground="red"
            ).grid(row=row, column=1, sticky=tk.E, padx=20)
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

        # Activity breakdown
        if data["activities"]:
            activity_frame = ttk.LabelFrame(
                self.scrollable_frame, text="💼 Revenue by Activity", padding="10"
            )
            activity_frame.grid(row=1, column=0, pady=10, sticky=(tk.W, tk.E))

            for idx, (activity, revenue) in enumerate(
                sorted(data["activities"].items(), key=lambda x: x[1], reverse=True)
            ):
                pct = (
                    (revenue / data["revenue_ht"] * 100)
                    if data["revenue_ht"] > 0
                    else 0
                )
                ttk.Label(activity_frame, text=f"{activity}:", font=("Arial", 10)).grid(
                    row=idx, column=0, sticky=tk.W, pady=2
                )
                ttk.Label(activity_frame, text=f"€{revenue:,.2f} ({pct:.1f}%)").grid(
                    row=idx, column=1, sticky=tk.E, padx=20, pady=2
                )

        # Location breakdown
        if data["locations"]:
            location_frame = ttk.LabelFrame(
                self.scrollable_frame, text="📍 Revenue by Location", padding="10"
            )
            location_frame.grid(row=2, column=0, pady=10, sticky=(tk.W, tk.E))

            for idx, (location, revenue) in enumerate(
                sorted(data["locations"].items(), key=lambda x: x[1], reverse=True)
            ):
                pct = (
                    (revenue / data["revenue_ht"] * 100)
                    if data["revenue_ht"] > 0
                    else 0
                )
                ttk.Label(location_frame, text=f"{location}:", font=("Arial", 10)).grid(
                    row=idx, column=0, sticky=tk.W, pady=2
                )
                ttk.Label(location_frame, text=f"€{revenue:,.2f} ({pct:.1f}%)").grid(
                    row=idx, column=1, sticky=tk.E, padx=20, pady=2
                )

        # Relative metrics
        metrics_frame = ttk.LabelFrame(
            self.scrollable_frame, text="📈 Relative Metrics", padding="10"
        )
        metrics_frame.grid(row=3, column=0, pady=10, sticky=(tk.W, tk.E))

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
