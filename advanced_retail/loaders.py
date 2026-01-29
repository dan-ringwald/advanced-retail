import os

import pandas as pd

from . import root_folder


def load_shopify_data(self):
    """STUB: Load Shopify revenue data"""
    # TODO: Read Export_type_Shopify.xlsx
    pass


def load_combo_data(self):
    try:
        # Load MasterData sheet
        file_path = os.path.join(root_folder, "combo.xlsm")
        combo_raw = pd.read_excel(file_path, sheet_name="MasterData")
        print(f"Loaded Combo: {len(combo_raw)} rows")

        # Clean up the data
        # Remove empty rows
        combo_raw = combo_raw.dropna(subset=["Employee"])

        # Convert hours to numeric
        combo_raw["Heures travaillées"] = pd.to_numeric(
            combo_raw["Heures travaillées"], errors="coerce"
        )

        print(f"Cleaned Combo: {len(combo_raw)} rows")

    except Exception as e:
        print(f"Error loading Combo data: {e}")
        combo_raw = None

    return combo_raw


def load_silae_data(self):
    """STUB: Load SILAE salary costs"""
    # TODO: Read Export_type_SILAE__Coût_salarial.xlsx
    pass


def load_pennylane_data(self):
    """STUB: Load PennyLane G&A expenses"""
    # TODO: Read pennylane_advanced_retail_factures.xlsx
    pass
