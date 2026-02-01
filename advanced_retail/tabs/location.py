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


class LocationTab:
    def __init__(self, parent, period_start, period_end):
        self.parent = parent
        self.period_start = period_start
        self.period_end = period_end

        self.frame = ttk.Frame(parent, padding="10")

        self.silae_data = None
        self.combo_data = None
        self.pennylane_data = None
        self.shopify_data = None
        self.location_data = {}
        self.totals = {}

        self.selected_location = tk.StringVar()

        self._create_ui()
        self._load_data()

    def _create_ui(self):
        """Create the UI components"""
        title = ttk.Label(
            self.frame,
            text="Location Analysis - P&L by Location",
            font=("Arial", 14, "bold"),
        )
        title.grid(row=0, column=0, columnspan=2, pady=10, sticky=tk.W)

        selection_frame = ttk.Frame(self.frame)
        selection_frame.grid(
            row=1, column=0, columnspan=2, pady=10, sticky=(tk.W, tk.E)
        )

        ttk.Label(selection_frame, text="Select Location:", font=("Arial", 11)).grid(
            row=0, column=0, padx=5
        )
        self.location_combo = ttk.Combobox(
            selection_frame,
            textvariable=self.selected_location,
            state="readonly",
            width=30,
        )
        self.location_combo.grid(row=0, column=1, padx=5)
        self.location_combo.bind("<<ComboboxSelected>>", self._on_location_selected)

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

            self._build_location_data()

            locations = sorted(self.location_data.keys())
            self.location_combo["values"] = locations
            if locations:
                self.location_combo.current(0)
                self._on_location_selected()

        except Exception as e:
            error_label = ttk.Label(
                self.scrollable_frame, text=f"Error loading data: {e}", foreground="red"
            )
            error_label.grid(row=0, column=0, pady=20)

    def _build_location_data(self):
        """Build P&L data by location"""
        # Get revenues by location from PennyLane
        pl_revenues = self.pennylane_data["revenues_by_location"]

        # Add Shopify revenues
        shopify_summary = self.shopify_data["summary"].iloc[0]

        # Initialize locations from Combo
        for location in self.combo_data["by_location"]["location"].unique():
            if pd.notna(location):
                self.location_data[location] = {
                    "revenue_ht": 0,
                    "revenue_ttc": 0,
                    "tva": 0,
                    "cogs": 0,
                    "gross_margin": 0,
                    "gross_margin_pct": 0,
                    "activities": {},
                }

        # Add PennyLane revenues
        for _, row in pl_revenues.iterrows():
            location = row["location"]
            if location in self.location_data:
                self.location_data[location]["revenue_ht"] += row["amount_ht"]
                self.location_data[location]["revenue_ttc"] += row["amount_ttc"]
                self.location_data[location]["tva"] += row["tva"]

                activity = row["activity"]
                if activity not in self.location_data[location]["activities"]:
                    self.location_data[location]["activities"][activity] = 0
                self.location_data[location]["activities"][activity] += row["amount_ht"]

        # Add Shopify revenues to TISS Biarritz
        if "TISS Biarritz" in self.location_data:
            self.location_data["TISS Biarritz"]["revenue_ht"] += shopify_summary[
                "revenue_ht"
            ]
            self.location_data["TISS Biarritz"]["revenue_ttc"] += shopify_summary[
                "revenue_ttc"
            ]
            self.location_data["TISS Biarritz"]["tva"] += shopify_summary["tax"]
            self.location_data["TISS Biarritz"]["cogs"] += shopify_summary["cogs_ht"]
            if "Retail Sales" not in self.location_data["TISS Biarritz"]["activities"]:
                self.location_data["TISS Biarritz"]["activities"]["Retail Sales"] = 0
            self.location_data["TISS Biarritz"]["activities"]["Retail Sales"] += (
                shopify_summary["revenue_ht"]
            )

        # Calculate COGS (HR costs allocated via Combo hours)
        location_hours = (
            self.combo_data["by_location"].groupby("location")["hours"].sum()
        )
        total_hr_cost = self.silae_data["summary"]["total_cost"].sum()
        total_hours = location_hours.sum()

        for location, hours in location_hours.items():
            if location in self.location_data and location != "Siège (HQ)":
                hr_cost = (
                    (hours / total_hours * total_hr_cost) if total_hours > 0 else 0
                )
                self.location_data[location]["cogs"] += hr_cost

        # Calculate margins
        for location, data in self.location_data.items():
            data["gross_margin"] = data["revenue_ht"] - data["cogs"]
            if data["revenue_ht"] > 0:
                data["gross_margin_pct"] = (
                    data["gross_margin"] / data["revenue_ht"] * 100
                )

        # Calculate totals
        self.totals["revenue_ht"] = sum(
            d["revenue_ht"] for d in self.location_data.values()
        )
        self.totals["gross_margin"] = sum(
            d["gross_margin"] for d in self.location_data.values()
        )

    def _on_location_selected(self, event=None):
        """Handle location selection"""
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        location = self.selected_location.get()
        if not location or location not in self.location_data:
            return

        data = self.location_data[location]

        # P&L section
        pnl_frame = ttk.LabelFrame(
            self.scrollable_frame, text=f"📊 P&L - {location}", padding="10"
        )
        pnl_frame.grid(row=0, column=0, pady=10, sticky=(tk.W, tk.E))

        # Revenues
        ttk.Label(pnl_frame, text="REVENUES", font=("Arial", 11, "bold")).grid(
            row=0, column=0, sticky=tk.W, pady=(0, 5)
        )
        ttk.Label(pnl_frame, text=f"Revenue HT:", font=("Arial", 10)).grid(
            row=1, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['revenue_ht']:,.2f}").grid(
            row=1, column=1, sticky=tk.E, padx=20
        )

        ttk.Label(pnl_frame, text=f"TVA:", font=("Arial", 10)).grid(
            row=2, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['tva']:,.2f}").grid(
            row=2, column=1, sticky=tk.E, padx=20
        )

        ttk.Label(pnl_frame, text=f"Revenue TTC:", font=("Arial", 10, "bold")).grid(
            row=3, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(
            pnl_frame, text=f"€{data['revenue_ttc']:,.2f}", font=("Arial", 10, "bold")
        ).grid(row=3, column=1, sticky=tk.E, padx=20)

        # COGS
        ttk.Label(pnl_frame, text="COGS", font=("Arial", 11, "bold")).grid(
            row=4, column=0, sticky=tk.W, pady=(15, 5)
        )
        ttk.Label(pnl_frame, text=f"Cost of Goods Sold:", font=("Arial", 10)).grid(
            row=5, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(pnl_frame, text=f"€{data['cogs']:,.2f}", foreground="red").grid(
            row=5, column=1, sticky=tk.E, padx=20
        )

        # Gross Margin
        ttk.Separator(pnl_frame, orient="horizontal").grid(
            row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10
        )
        ttk.Label(pnl_frame, text="GROSS MARGIN", font=("Arial", 11, "bold")).grid(
            row=7, column=0, sticky=tk.W, pady=(0, 5)
        )
        ttk.Label(pnl_frame, text=f"Gross Margin:", font=("Arial", 10, "bold")).grid(
            row=8, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(
            pnl_frame,
            text=f"€{data['gross_margin']:,.2f}",
            font=("Arial", 10, "bold"),
            foreground="green",
        ).grid(row=8, column=1, sticky=tk.E, padx=20)

        ttk.Label(pnl_frame, text=f"Gross Margin %:", font=("Arial", 10, "bold")).grid(
            row=9, column=0, sticky=tk.W, padx=(20, 0)
        )
        ttk.Label(
            pnl_frame,
            text=f"{data['gross_margin_pct']:.1f}%",
            font=("Arial", 10, "bold"),
            foreground="green",
        ).grid(row=9, column=1, sticky=tk.E, padx=20)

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

        # Relative metrics
        metrics_frame = ttk.LabelFrame(
            self.scrollable_frame, text="📈 Relative Metrics", padding="10"
        )
        metrics_frame.grid(row=2, column=0, pady=10, sticky=(tk.W, tk.E))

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
