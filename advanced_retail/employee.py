import tkinter as tk
from tkinter import ttk


def filter_employees(dashboard):
    """STUB: Filter employee list based on search"""
    # TODO: Filter tree based on search_var
    print(f"STUB: Filtering employees by '{dashboard.employee_search_var.get()}'")
    pass


def clear_employee_filter(dashboard):
    """STUB: Clear employee search filter"""
    dashboard.employee_search_var.set("")
    # TODO: Refresh employee list
    print("STUB: Clearing employee filter")
    pass


def sort_employees(dashboard, column):
    """STUB: Sort employee table by column"""
    # TODO: Sort treeview by selected column
    print(f"STUB: Sorting employees by {column}")
    pass


def show_employee_details(dashboard, event):
    """STUB: Show detailed view for selected employee"""
    # TODO: Open popup with employee detail breakdown
    selection = dashboard.employee_tree.selection()
    if selection:
        print(f"STUB: Showing details for employee")
    pass


def setup_employee_tab(dashboard):
    """Setup By Employee tab"""
    summary_frame = tk.Frame(dashboard.tab_employee, bg="#ecf0f1", height=80)
    summary_frame.pack(fill="x", padx=10, pady=10)
    summary_frame.pack_propagate(False)

    stats = [
        ("Total Employees", "48"),
        ("Total Hours", "0"),
        ("Avg Hours/Employee", "0"),
        ("Total Cost", "€0"),
    ]

    for i, (label, value) in enumerate(stats):
        stat_frame = tk.Frame(summary_frame, bg="#ecf0f1")
        stat_frame.pack(side="left", expand=True, fill="both", padx=10)

        tk.Label(
            stat_frame, text=label, font=("Arial", 10), bg="#ecf0f1", fg="#7f8c8d"
        ).pack()

        tk.Label(
            stat_frame,
            text=value,
            font=("Arial", 18, "bold"),
            bg="#ecf0f1",
            fg="#2c3e50",
        ).pack()

    # Search/filter bar
    filter_frame = tk.Frame(dashboard.tab_employee)
    filter_frame.pack(fill="x", padx=10, pady=(0, 10))

    tk.Label(filter_frame, text="Search:", font=("Arial", 10)).pack(
        side="left", padx=(0, 5)
    )

    dashboard.employee_search_var = tk.StringVar()
    search_entry = tk.Entry(
        filter_frame, textvariable=dashboard.employee_search_var, width=30
    )
    search_entry.pack(side="left", padx=(0, 10))

    tk.Button(filter_frame, text="Filter", command=filter_employees).pack(
        side="left", padx=5
    )

    tk.Button(filter_frame, text="Clear", command=dashboard.clear_employee_filter).pack(
        side="left"
    )

    # Employee table
    table_frame = tk.Frame(dashboard.tab_employee)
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
    dashboard.employee_tree = ttk.Treeview(
        table_frame,
        columns=columns,
        show="headings",
        yscrollcommand=vsb.set,
        xscrollcommand=hsb.set,
    )

    vsb.config(command=dashboard.employee_tree.yview)
    hsb.config(command=dashboard.employee_tree.xview)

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
        dashboard.employee_tree.heading(
            col, text=header, command=lambda c=col: dashboard.sort_employees(c)
        )
        dashboard.employee_tree.column(
            col, width=width, anchor="w" if col == "employee" else "center"
        )

    # Pack scrollbars and tree
    vsb.pack(side="right", fill="y")
    hsb.pack(side="bottom", fill="x")
    dashboard.employee_tree.pack(fill="both", expand=True)

    # Bind double-click for details
    dashboard.employee_tree.bind("<Double-1>", dashboard.show_employee_details)

    return dashboard.employee_tree


# ==================== EMPLOYEE TAB HELPERS ====================


def process_employee_data(combo_raw):
    """Process Combo data to create employee summary"""
    if combo_raw is None or len(combo_raw) == 0:
        print("No Combo data to process")
        return

    # Group by employee
    employee_groups = combo_raw.groupby("Employee")

    employee_data = []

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

        employee_data.append(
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
    employee_data.sort(key=lambda x: x["employee"])
    print(f"Processed {len(employee_data)} employees")


def refresh_employee_tab(employee_tree, employee_data):
    """Refresh By Employee display"""
    # Clear existing data
    for item in employee_tree.get_children():
        employee_tree.delete(item)

    # Update summary stats
    if employee_data:
        total_employees = len(employee_data)
        total_hours = sum(e["total_hours"] for e in employee_data)
        avg_hours = total_hours / total_employees if total_employees > 0 else 0
        total_cost = sum(e["cost"] for e in employee_data)

        # Update summary labels (need to store references)
        # For now, just print
        print(
            f"Stats: {total_employees} employees, {total_hours:.1f} hours, €{total_cost:.2f}"
        )

    # Populate table
    for emp in employee_data:
        employee_tree.insert(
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

    return employee_tree, employee_data
