import tkinter as tk
from tkinter import ttk

import pandas as pd
from unidecode import unidecode

from advanced_retail.loaders import (
    apply_all_corrections,
    load_combo_data,
    load_pennylane_data,
    load_shopify_data,
    load_silae_data,
)


class EmployeeTab:
    def __init__(self, parent, period_start, period_end):
        self.parent = parent
        self.period_start = period_start
        self.period_end = period_end

        # Create frame for this tab
        self.frame = ttk.Frame(parent, padding="10")

        # Data containers
        self.silae_data = None
        self.combo_data = None
        self.employee_data = {}

        # Selected employee
        self.selected_employee = tk.StringVar()

        # Initialize UI
        self._create_ui()

        # Load data
        self._load_data()

    def _create_ui(self):
        """Create the UI components"""
        # Title
        title = ttk.Label(
            self.frame, text="Employee Analysis", font=("Arial", 14, "bold")
        )
        title.grid(row=0, column=0, columnspan=2, pady=10, sticky=tk.W)

        # Employee selection
        selection_frame = ttk.Frame(self.frame)
        selection_frame.grid(
            row=1, column=0, columnspan=2, pady=10, sticky=(tk.W, tk.E)
        )

        ttk.Label(selection_frame, text="Select Employee:", font=("Arial", 11)).grid(
            row=0, column=0, padx=5
        )
        self.employee_combo = ttk.Combobox(
            selection_frame,
            textvariable=self.selected_employee,
            state="readonly",
            width=40,
        )
        self.employee_combo.grid(row=0, column=1, padx=5)
        self.employee_combo.bind("<<ComboboxSelected>>", self._on_employee_selected)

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
            self.combo_data = load_combo_data()
            self.silae_data, self.combo_data, self.pennylane_data, self.shopify_data = (
                apply_all_corrections(
                    load_silae_data(),
                    load_combo_data(),
                    load_pennylane_data(),
                    load_shopify_data(),
                )
            )

            # Build employee data
            self._build_employee_data()

            # Populate employee list
            employees = sorted(self.employee_data.keys())
            self.employee_combo["values"] = employees
            if employees:
                self.employee_combo.current(0)
                self._on_employee_selected()

        except Exception as e:
            error_label = ttk.Label(
                self.scrollable_frame, text=f"Error loading data: {e}", foreground="red"
            )
            error_label.grid(row=0, column=0, pady=20)

    def _build_employee_data(self):
        """Build combined employee data from Silae and Combo"""
        from unidecode import unidecode

        def normalize_name(name):
            """Normalize name: uppercase, remove accents, replace hyphens with spaces"""
            normalized = unidecode(str(name).upper().strip())
            normalized = normalized.replace("-", " ")
            return normalized

        def parse_combo_name(combo_name):
            """Parse Combo name format: 'FirstName LASTNAME' -> (firstname, lastname)"""
            parts = combo_name.split()
            first_parts = []
            last_parts = []

            for part in parts:
                if part.isupper():
                    last_parts.append(part)
                else:
                    first_parts.append(part)

            return " ".join(first_parts), " ".join(last_parts)

        def match_employee(silae_name, combo_name):
            """Check if combo name matches silae name - handles composite names"""
            silae_normalized = normalize_name(silae_name)
            first, last = parse_combo_name(combo_name)
            first_norm = normalize_name(first)
            last_norm = normalize_name(last)

            # Get individual parts of each name component
            silae_parts = set(silae_normalized.split())
            first_parts = set(first_norm.split())
            last_parts = set(last_norm.split())

            # Check if all first name parts and all last name parts are in silae
            first_match = len(first_parts) > 0 and first_parts.issubset(silae_parts)
            last_match = len(last_parts) > 0 and last_parts.issubset(silae_parts)

            return first_match and last_match

        # Get data
        salaries = self.silae_data["summary"]
        allocations = self.combo_data["allocation"]
        hours_summary = self.combo_data["employee_summary"]

        # Create mapping from Silae to Combo employee names
        silae_to_combo = {}
        for _, silae_row in salaries.iterrows():
            silae_full = silae_row["employee"]
            silae_name = silae_row["employee_name"]

            matched = False
            for _, combo_row in hours_summary.iterrows():
                combo_name = combo_row["employee"]
                if match_employee(silae_name, combo_name):
                    silae_to_combo[silae_name] = combo_name
                    print(f"Matched: Silae '{silae_name}' -> Combo '{combo_name}'")
                    matched = True
                    break

            if not matched:
                for _, combo_row in hours_summary.iterrows():
                    combo_name = combo_row["employee"]
                    if any(
                        part in normalize_name(combo_name)
                        for part in normalize_name(silae_name).split()
                    ):
                        print(
                            f"    - '{combo_name}' (normalized: '{normalize_name(combo_name)}')"
                        )

        print(f"\nMatched {len(silae_to_combo)} out of {len(salaries)} employees\n")

        # Build employee data
        for _, sal_row in salaries.iterrows():
            emp_name = sal_row["employee_name"]
            combo_name = silae_to_combo.get(emp_name)

            if combo_name:
                hours_data = hours_summary[hours_summary["employee"] == combo_name]
                total_hours = (
                    hours_data["total_hours"].iloc[0] if not hours_data.empty else 0
                )
                emp_allocations = allocations[allocations["employee"] == combo_name]
            else:
                print(f"WARNING: No Combo match for '{emp_name}'")
                total_hours = 0
                emp_allocations = pd.DataFrame()

            hourly_wage = sal_row["total_cost"] / total_hours if total_hours > 0 else 0

            self.employee_data[emp_name] = {
                "gross_salary": sal_row["gross_salary"],
                "total_cost": sal_row["total_cost"],
                "total_hours": total_hours,
                "hourly_wage": hourly_wage,
                "allocations": emp_allocations,
            }

        print("=== END DEBUG ===\n")

    def _on_employee_selected(self, event=None):
        """Handle employee selection"""
        # Clear previous content
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        emp_name = self.selected_employee.get()
        if not emp_name or emp_name not in self.employee_data:
            return

        data = self.employee_data[emp_name]

        # Employee summary section
        summary_frame = ttk.LabelFrame(
            self.scrollable_frame, text="💰 Compensation Summary", padding="10"
        )
        summary_frame.grid(row=0, column=0, pady=10, sticky=(tk.W, tk.E))

        ttk.Label(
            summary_frame, text=f"Gross Salary:", font=("Arial", 10, "bold")
        ).grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Label(summary_frame, text=f"€{data['gross_salary']:,.2f}").grid(
            row=0, column=1, sticky=tk.E, pady=2, padx=20
        )

        ttk.Label(
            summary_frame, text=f"Total Cost (Employer):", font=("Arial", 10, "bold")
        ).grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Label(summary_frame, text=f"€{data['total_cost']:,.2f}").grid(
            row=1, column=1, sticky=tk.E, pady=2, padx=20
        )

        ttk.Label(
            summary_frame, text=f"Hours Worked:", font=("Arial", 10, "bold")
        ).grid(row=2, column=0, sticky=tk.W, pady=2)
        ttk.Label(summary_frame, text=f"{data['total_hours']:.2f}h").grid(
            row=2, column=1, sticky=tk.E, pady=2, padx=20
        )

        ttk.Label(
            summary_frame, text=f"Hourly Wage (Cost):", font=("Arial", 10, "bold")
        ).grid(row=3, column=0, sticky=tk.W, pady=2)
        ttk.Label(
            summary_frame,
            text=f"€{data['hourly_wage']:.2f}/h",
            font=("Arial", 10, "bold"),
            foreground="blue",
        ).grid(row=3, column=1, sticky=tk.E, pady=2, padx=20)

        # Time allocation section
        alloc_frame = ttk.LabelFrame(
            self.scrollable_frame, text="⏰ Time Allocation", padding="10"
        )
        alloc_frame.grid(row=1, column=0, pady=10, sticky=(tk.W, tk.E))

        if not data["allocations"].empty:
            # Create treeview for allocations
            tree = ttk.Treeview(
                alloc_frame,
                columns=("Activity", "Brand", "Location", "Hours", "Percentage"),
                show="headings",
                height=10,
            )

            tree.heading("Activity", text="Activity")
            tree.heading("Brand", text="Brand")
            tree.heading("Location", text="Location")
            tree.heading("Hours", text="Hours")
            tree.heading("Percentage", text="%")

            tree.column("Activity", width=150)
            tree.column("Brand", width=200)
            tree.column("Location", width=150)
            tree.column("Hours", width=80, anchor="e")
            tree.column("Percentage", width=80, anchor="e")

            for _, row in data["allocations"].iterrows():
                tree.insert(
                    "",
                    "end",
                    values=(
                        row["activity"],
                        row["brand"],
                        row["location"] if not pd.isna(row["location"]) else "",
                        f"{row['hours']:.1f}",
                        f"{row['percentage']:.1f}%",
                    ),
                )

            tree.grid(row=0, column=0, sticky=(tk.W, tk.E))

            # Add scrollbar
            tree_scroll = ttk.Scrollbar(
                alloc_frame, orient="vertical", command=tree.yview
            )
            tree_scroll.grid(row=0, column=1, sticky=(tk.N, tk.S))
            tree.configure(yscrollcommand=tree_scroll.set)
        else:
            ttk.Label(alloc_frame, text="No time allocation data available").grid(
                row=0, column=0
            )
