import os

import pandas as pd

root_folder = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(root_folder, "..", "..", "data")


def load_combo_data() -> dict:
    """
    Load time allocation data from Combo file

    Returns:
        Dictionary containing:
        - 'employee_summary': Total hours per employee
        - 'by_brand': Hours worked by employee and brand
        - 'by_location': Hours worked by employee and location
        - 'by_activity': Hours worked by employee and activity type
        - 'allocation': Employee allocation percentages across brands/locations
        - 'raw_data': Full MasterData with parsed location/brand
    """
    # Load MasterData sheet
    df = pd.read_excel(os.path.join(DATA_DIR, "combo.xlsm"), sheet_name="MasterData")

    # Keep only rows with actual hours worked
    df = df[df["Heures travaillées"].notna()].copy()

    # Parse location from Marque column
    def extract_location(marque):
        if pd.isna(marque):
            return None
        if marque == "Siège":
            return "Siège"
        if marque.startswith("TISS"):
            return "TISS"
        parts = marque.split(" - ", 1)
        if len(parts) > 0:
            return parts[0]
        return None

    def extract_brand_name(marque):
        if pd.isna(marque):
            return None
        if marque in ["Siège"]:
            return marque
        parts = marque.split(" - ", 1)
        if len(parts) > 1:
            return parts[1]
        return marque

    def determine_activity(marque):
        """Determine activity type based on brand/location"""
        if pd.isna(marque):
            return None
        if marque == "Siège":
            return "Headquarters"
        if marque.startswith("TISS"):
            return "Retail Sales"
        if any(marque.startswith(prefix) for prefix in ["BHV", "GLH", "LBM", "PH"]):
            return "Retail Management"
        return "Other"

    df["location"] = df["Marque"].apply(extract_location)
    df["brand_name"] = df["Marque"].apply(extract_brand_name)
    df["activity"] = df["Marque"].apply(determine_activity)

    # Map location codes to full names
    location_mapping = {
        "BHV": "BHV",
        "GLH": "Galeries Lafayette",
        "LBM": "Le Bon Marché",
        "PH": "Printemps",
        "TISS": "TISS Biarritz",
        "Siège": "Siège (HQ)",
    }
    df["location_full"] = df["location"].map(location_mapping).fillna(df["location"])

    # 1. Employee summary
    employee_summary = (
        df.groupby("Employee").agg({"Heures travaillées": "sum"}).reset_index()
    )
    employee_summary.columns = ["employee", "total_hours"]
    employee_summary = employee_summary.sort_values("total_hours", ascending=False)

    # 2. By brand
    by_brand = (
        df.groupby(["Employee", "Marque", "brand_name", "location", "activity"])
        .agg({"Heures travaillées": "sum"})
        .reset_index()
    )
    by_brand.columns = [
        "employee",
        "marque_full",
        "brand_name",
        "location",
        "activity",
        "hours",
    ]
    by_brand = by_brand.sort_values(["employee", "hours"], ascending=[True, False])

    # 3. By location
    by_location = (
        df.groupby(["Employee", "location", "location_full"])
        .agg({"Heures travaillées": "sum"})
        .reset_index()
    )
    by_location.columns = ["employee", "location_code", "location", "hours"]
    by_location = by_location.sort_values(
        ["employee", "hours"], ascending=[True, False]
    )

    # 4. By activity
    by_activity = (
        df.groupby(["Employee", "activity"])
        .agg({"Heures travaillées": "sum"})
        .reset_index()
    )
    by_activity.columns = ["employee", "activity", "hours"]
    by_activity = by_activity.sort_values(
        ["employee", "hours"], ascending=[True, False]
    )

    # 5. Employee allocation percentages
    employee_allocation = []
    for emp in employee_summary["employee"].unique():
        emp_data = by_brand[by_brand["employee"] == emp].copy()
        total_hours = emp_data["hours"].sum()

        for _, row in emp_data.iterrows():
            employee_allocation.append(
                {
                    "employee": emp,
                    "brand": row["brand_name"],
                    "location": row["location"],
                    "activity": row["activity"],
                    "hours": row["hours"],
                    "percentage": (
                        (row["hours"] / total_hours * 100) if total_hours > 0 else 0
                    ),
                }
            )

    allocation_df = pd.DataFrame(employee_allocation)

    return {
        "employee_summary": employee_summary,
        "by_brand": by_brand,
        "by_location": by_location,
        "by_activity": by_activity,
        "allocation": allocation_df,
        "raw_data": df,
    }
