import tkinter as tk
from tkinter import ttk


def setup_location_tab(dashboard):
    """Setup By Location tab"""
    label = tk.Label(
        dashboard.tab_location,
        text="Hello World - By Location",
        font=("Arial", 24),
        pady=50,
    )
    label.pack()
