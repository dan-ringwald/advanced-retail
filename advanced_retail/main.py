# main.py
import tkinter as tk
from tkinter import ttk

from advanced_retail.tabs.activity import ActivityTab
from advanced_retail.tabs.brand import BrandTab
from advanced_retail.tabs.employee import EmployeeTab
from advanced_retail.tabs.location import LocationTab
from advanced_retail.tabs.overall import OverallTab


class AdvancedRetailFPAApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced Retail - FP&A Dashboard")
        self.root.geometry("1200x800")

        # Period selection (frozen to September 2025 for now)
        self.period_start = tk.StringVar(value="September 2025")
        self.period_end = tk.StringVar(value="September 2025")

        # Available periods
        self.available_periods = ["September 2025"]

        # Create main container
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)

        # Period selection frame
        period_frame = ttk.LabelFrame(main_frame, text="Analysis Period", padding="10")
        period_frame.grid(row=0, column=0, pady=10, sticky=(tk.W, tk.E))

        # From period
        ttk.Label(period_frame, text="From:").grid(row=0, column=0, padx=5)
        from_combo = ttk.Combobox(
            period_frame,
            textvariable=self.period_start,
            values=self.available_periods,
            state="readonly",
            width=20,
        )
        from_combo.grid(row=0, column=1, padx=5)

        # To period
        ttk.Label(period_frame, text="To:").grid(row=0, column=2, padx=(20, 5))
        to_combo = ttk.Combobox(
            period_frame,
            textvariable=self.period_end,
            values=self.available_periods,
            state="readonly",
            width=20,
        )
        to_combo.grid(row=0, column=3, padx=5)

        # Refresh button
        refresh_btn = ttk.Button(
            period_frame, text="Refresh", command=self._refresh_data
        )
        refresh_btn.grid(row=0, column=4, padx=20)

        # Create notebook (tabs)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Initialize tabs
        self.overall_tab = OverallTab(
            self.notebook, self.period_start.get(), self.period_end.get()
        )
        self.activity_tab = ActivityTab(
            self.notebook, self.period_start.get(), self.period_end.get()
        )
        self.brand_tab = BrandTab(
            self.notebook, self.period_start.get(), self.period_end.get()
        )
        self.location_tab = LocationTab(
            self.notebook, self.period_start.get(), self.period_end.get()
        )
        self.employee_tab = EmployeeTab(
            self.notebook, self.period_start.get(), self.period_end.get()
        )

        # Add tabs to notebook
        self.notebook.add(self.overall_tab.frame, text="📊 Overall FP&A")
        self.notebook.add(self.activity_tab.frame, text="💼 By Activity")
        self.notebook.add(self.brand_tab.frame, text="🏷️ By Brand")
        self.notebook.add(self.location_tab.frame, text="📍 By Location")
        self.notebook.add(self.employee_tab.frame, text="👥 By Employee")

    def _refresh_data(self):
        """Refresh all tabs with selected period"""
        # TODO: Implement data refresh for all tabs
        print(
            f"Refreshing data for period: {self.period_start.get()} to {self.period_end.get()}"
        )


def main():
    root = tk.Tk()
    app = AdvancedRetailFPAApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
