#!/usr/bin/env python3
"""
Advanced Retail P&L Dashboard - Tkinter Demo
Simple 5-tab interface with stubs for future logic
"""

import os
import tkinter as tk
from tkinter import ttk

import pandas as pd

from advanced_retail import root_folder


class PLDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced Retail - P&L Dashboard - Septembre 2025")
        self.root.geometry("1200x800")

        # Data storage
        self.employee_data = []
        self.combo_raw = None

        # Create main container
        self.setup_ui()

        # Load data
        self.load_data()

        # Initialize displays
        self.refresh_all_tabs()

    def setup_ui(self):
        """Setup the main UI with tab control"""
        # Header
        header = tk.Frame(self.root, bg="#2c3e50", height=60)
        header.pack(fill="x", side="top")

        title = tk.Label(
            header,
            text="ADVANCED RETAIL - P&L Dashboard",
            font=("Arial", 18, "bold"),
            bg="#2c3e50",
            fg="white",
        )
        title.pack(pady=15)

        # Tab control
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # Create 5 tabs
        self.tab_overall = ttk.Frame(self.notebook)
        self.tab_activity = ttk.Frame(self.notebook)
        self.tab_brand = ttk.Frame(self.notebook)
        self.tab_location = ttk.Frame(self.notebook)
        self.tab_employee = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_overall, text="📊 Overall P&L")
        self.notebook.add(self.tab_activity, text="📈 By Activity")
        self.notebook.add(self.tab_brand, text="🏷️ By Brand")
        self.notebook.add(self.tab_location, text="📍 By Location")
        self.notebook.add(self.tab_employee, text="👥 By Employee")

        # Setup each tab
        self.setup_overall_tab()
        self.setup_activity_tab()
        self.setup_brand_tab()
        self.setup_location_tab()
        self.setup_employee_tab()

    # ==================== DATA LOADING STUBS ====================

    def load_data(self):
        """Load data from Excel files"""
        print("Loading data from files...")
        self.load_combo_data()
        self.process_employee_data()
        print(f"Loaded {len(self.employee_data)} employees")

    def load_shopify_data(self):
        """STUB: Load Shopify revenue data"""
        # TODO: Read Export_type_Shopify.xlsx
        pass

    def load_combo_data(self):
        """Load Combo hours/COGS data"""
        try:
            # Load MasterData sheet
            file_path = os.path.join(root_folder, "..", "data", "combo.xlsm")
            self.combo_raw = pd.read_excel(file_path, sheet_name="MasterData")
            print(f"Loaded Combo: {len(self.combo_raw)} rows")

            # Clean up the data
            # Remove empty rows
            self.combo_raw = self.combo_raw.dropna(subset=["Employee"])

            # Convert hours to numeric
            self.combo_raw["Heures travaillées"] = pd.to_numeric(
                self.combo_raw["Heures travaillées"], errors="coerce"
            )

            print(f"Cleaned Combo: {len(self.combo_raw)} rows")

        except Exception as e:
            print(f"Error loading Combo data: {e}")
            self.combo_raw = None

    def load_silae_data(self):
        """STUB: Load SILAE salary costs"""
        # TODO: Read Export_type_SILAE__Coût_salarial.xlsx
        pass

    def load_pennylane_data(self):
        """STUB: Load PennyLane G&A expenses"""
        # TODO: Read pennylane_advanced_retail_factures.xlsx
        pass

    # ==================== DATA PROCESSING STUBS ====================

    def calculate_revenues(self):
        """STUB: Calculate total revenues"""
        # TODO: Sum Shopify sales by activity/brand/location
        return 0

    def calculate_cogs(self):
        """STUB: Calculate total COGS (salaries)"""
        # TODO: Aggregate Combo hours * rates + overtime + CP provisions
        return 0

    def calculate_ga(self):
        """STUB: Calculate G&A expenses"""
        # TODO: Categorize PennyLane invoices
        return 0

    def calculate_pl_by_activity(self):
        """STUB: Calculate P&L segmented by activity"""
        # TODO: Return dict with Retail Ops, Retail Sales, Consulting, Wholesale
        return {}

    def calculate_pl_by_brand(self):
        """STUB: Calculate P&L segmented by brand"""
        # TODO: Map Combo brands to revenues and costs
        return {}

    def calculate_pl_by_location(self):
        """STUB: Calculate P&L segmented by location"""
        # TODO: Parse Combo locations (GL, BM, Printemps, BHV, Biarritz)
        return {}

    def calculate_pl_by_employee(self):
        """STUB: Calculate costs and attribution by employee"""
        # TODO: Aggregate per employee with hours, costs, brands
        return []

    def process_employee_data(self):
        """Process Combo data to create employee summary"""
        if self.combo_raw is None or len(self.combo_raw) == 0:
            print("No Combo data to process")
            return

        # Group by employee
        employee_groups = self.combo_raw.groupby("Employee")

        self.employee_data = []

        for employee_name, group in employee_groups:
            # Calculate total hours
            total_hours = group["Heures travaillées"].sum()

            # Extract unique brands (from Marque field)
            brands = group["Marque"].dropna().unique()
            brands_str = ", ".join([str(b) for b in brands[:3]])  # First 3 brands
            if len(brands) > 3:
                brands_str += f" (+{len(brands) - 3})"

            # Extract locations from Marque field (format: "LOCATION - BRAND")
            locations = set()
            for marque in group["Marque"].dropna():
                if " - " in str(marque):
                    location = str(marque).split(" - ")[0]
                    locations.add(location)
            locations_str = ", ".join(sorted(locations))

            # For now, estimate regular/overtime/sunday
            # TODO: Parse individual employee sheets for accurate breakdown
            regular_hours = total_hours * 0.85  # Estimate 85% regular
            overtime_hours = total_hours * 0.10  # Estimate 10% overtime
            sunday_hours = total_hours * 0.05  # Estimate 5% sunday

            # Estimate cost (€22/hour base rate for demo)
            # TODO: Load actual rates from SILAE
            base_cost = regular_hours * 22
            overtime_cost = overtime_hours * 22 * 1.25
            sunday_cost = sunday_hours * 22 * 1.5
            total_cost = base_cost + overtime_cost + sunday_cost

            self.employee_data.append(
                {
                    "employee": employee_name,
                    "total_hours": round(total_hours, 1),
                    "regular": round(regular_hours, 1),
                    "overtime": round(overtime_hours, 1),
                    "sunday": round(sunday_hours, 1),
                    "brands": brands_str,
                    "locations": locations_str,
                    "cost": round(total_cost, 2),
                }
            )

        # Sort by employee name
        self.employee_data.sort(key=lambda x: x["employee"])

        print(f"Processed {len(self.employee_data)} employees")

    # ==================== TAB SETUP ====================

    def setup_overall_tab(self):
        """Setup Overall P&L tab"""
        label = tk.Label(
            self.tab_overall,
            text="Hello World - Overall P&L",
            font=("Arial", 24),
            pady=50,
        )
        label.pack()

    def setup_activity_tab(self):
        """Setup By Activity tab"""
        label = tk.Label(
            self.tab_activity,
            text="Hello World - By Activity",
            font=("Arial", 24),
            pady=50,
        )
        label.pack()

    def setup_brand_tab(self):
        """Setup By Brand tab"""
        label = tk.Label(
            self.tab_brand, text="Hello World - By Brand", font=("Arial", 24), pady=50
        )
        label.pack()

    def setup_location_tab(self):
        """Setup By Location tab"""
        label = tk.Label(
            self.tab_location,
            text="Hello World - By Location",
            font=("Arial", 24),
            pady=50,
        )
        label.pack()

    def setup_employee_tab(self):
        """Setup By Employee tab"""
        # Summary stats at top
        summary_frame = tk.Frame(self.tab_employee, bg="#ecf0f1", height=80)
        summary_frame.pack(fill="x", padx=10, pady=10)
        summary_frame.pack_propagate(False)

        self.employee_stats_labels = {}

        stats = [
            ("total_employees", "Total Employees", "0"),
            ("total_hours", "Total Hours", "0"),
            ("avg_hours", "Avg Hours/Employee", "0"),
            ("total_cost", "Total Cost", "€0"),
        ]

        for key, label, value in stats:
            stat_frame = tk.Frame(summary_frame, bg="#ecf0f1")
            stat_frame.pack(side="left", expand=True, fill="both", padx=10)

            tk.Label(
                stat_frame, text=label, font=("Arial", 10), bg="#ecf0f1", fg="#7f8c8d"
            ).pack()

            value_label = tk.Label(
                stat_frame,
                text=value,
                font=("Arial", 18, "bold"),
                bg="#ecf0f1",
                fg="#2c3e50",
            )
            value_label.pack()
            self.employee_stats_labels[key] = value_label

        # Search/filter bar
        filter_frame = tk.Frame(self.tab_employee)
        filter_frame.pack(fill="x", padx=10, pady=(0, 10))

        tk.Label(filter_frame, text="Search:", font=("Arial", 10)).pack(
            side="left", padx=(0, 5)
        )

        self.employee_search_var = tk.StringVar()
        search_entry = tk.Entry(
            filter_frame, textvariable=self.employee_search_var, width=30
        )
        search_entry.pack(side="left", padx=(0, 10))

        tk.Button(filter_frame, text="Filter", command=self.filter_employees).pack(
            side="left", padx=5
        )

        tk.Button(filter_frame, text="Clear", command=self.clear_employee_filter).pack(
            side="left"
        )

        # Employee table
        table_frame = tk.Frame(self.tab_employee)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient="vertical")
        hsb = ttk.Scrollbar(table_frame, orient="horizontal")

        # Treeview
        columns = (
            "employee",
            "total_hours",
            "regular",
            "overtime",
            "sunday",
            "brands",
            "locations",
            "cost",
        )
        self.employee_tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set,
        )

        vsb.config(command=self.employee_tree.yview)
        hsb.config(command=self.employee_tree.xview)

        # Column headers
        headers = [
            ("employee", "Employee", 200),
            ("total_hours", "Total Hours", 100),
            ("regular", "Regular", 80),
            ("overtime", "Overtime", 80),
            ("sunday", "Sunday", 80),
            ("brands", "Brands", 150),
            ("locations", "Locations", 150),
            ("cost", "Cost (€)", 100),
        ]

        for col, header, width in headers:
            self.employee_tree.heading(
                col, text=header, command=lambda c=col: self.sort_employees(c)
            )
            self.employee_tree.column(
                col, width=width, anchor="w" if col == "employee" else "center"
            )

        # Pack scrollbars and tree
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")
        self.employee_tree.pack(fill="both", expand=True)

        # Bind double-click for details
        self.employee_tree.bind("<Double-1>", self.show_employee_details)

    # ==================== TAB REFRESH STUBS ====================

    def refresh_all_tabs(self):
        """Refresh all tab displays"""
        print("Refreshing all tabs...")
        self.refresh_employee_tab()
        # TODO: Call other refresh methods when implemented
        # self.refresh_overall_tab()
        # self.refresh_activity_tab()
        # self.refresh_brand_tab()
        # self.refresh_location_tab()

    def refresh_overall_tab(self):
        """STUB: Refresh Overall P&L display"""
        # TODO: Update widgets with calculated P&L data
        pass

    def refresh_activity_tab(self):
        """STUB: Refresh By Activity display"""
        # TODO: Update table/chart with activity breakdown
        pass

    def refresh_brand_tab(self):
        """STUB: Refresh By Brand display"""
        # TODO: Update table/chart with brand breakdown
        pass

    def refresh_location_tab(self):
        """STUB: Refresh By Location display"""
        # TODO: Update table/chart with location breakdown
        pass

    def refresh_employee_tab(self):
        """Refresh By Employee display"""
        # Clear existing data
        for item in self.employee_tree.get_children():
            self.employee_tree.delete(item)

        # Update summary stats
        if self.employee_data:
            total_employees = len(self.employee_data)
            total_hours = sum(e["total_hours"] for e in self.employee_data)
            avg_hours = total_hours / total_employees if total_employees > 0 else 0
            total_cost = sum(e["cost"] for e in self.employee_data)

            # Update summary labels
            self.employee_stats_labels["total_employees"].config(
                text=str(total_employees)
            )
            self.employee_stats_labels["total_hours"].config(text=f"{total_hours:,.1f}")
            self.employee_stats_labels["avg_hours"].config(text=f"{avg_hours:,.1f}")
            self.employee_stats_labels["total_cost"].config(text=f"€{total_cost:,.2f}")

        # Populate table
        for emp in self.employee_data:
            self.employee_tree.insert(
                "",
                "end",
                values=(
                    emp["employee"],
                    emp["total_hours"],
                    emp["regular"],
                    emp["overtime"],
                    emp["sunday"],
                    emp["brands"],
                    emp["locations"],
                    f"€{emp['cost']:,.2f}",
                ),
            )

    # ==================== EMPLOYEE TAB HELPERS ====================

    def filter_employees(self):
        """STUB: Filter employee list based on search"""
        # TODO: Filter tree based on search_var
        print(f"STUB: Filtering employees by '{self.employee_search_var.get()}'")
        pass

    def clear_employee_filter(self):
        """STUB: Clear employee search filter"""
        self.employee_search_var.set("")
        # TODO: Refresh employee list
        print("STUB: Clearing employee filter")
        pass

    def sort_employees(self, column):
        """STUB: Sort employee table by column"""
        # TODO: Sort treeview by selected column
        print(f"STUB: Sorting employees by {column}")
        pass

    def show_employee_details(self, event):
        """STUB: Show detailed view for selected employee"""
        # TODO: Open popup with employee detail breakdown
        selection = self.employee_tree.selection()
        if selection:
            print(f"STUB: Showing details for employee")
        pass


def main():
    root = tk.Tk()
    app = PLDashboard(root)
    root.mainloop()


if __name__ == "__main__":
    main()
