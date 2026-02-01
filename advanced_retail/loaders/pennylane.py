import os

import pandas as pd

root_folder = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(root_folder, "..", "..", "data")


def load_pennylane_data() -> dict:
    """
    Load revenue and expense data from PennyLane invoices file

    Returns:
        Dictionary containing:
        - 'invoices': Full invoice headers
        - 'invoice_lines': Detailed invoice lines
        - 'revenues_by_activity': Revenue breakdown by activity type
        - 'revenues_by_client': Revenue breakdown by client/brand
        - 'revenues_by_location': Revenue breakdown by location
        - 'expenses': G&A and other expenses
    """

    filepath = os.path.join(DATA_DIR, "pennylane.xlsx")

    # Load both sheets
    df_invoices = pd.read_excel(filepath, sheet_name="Factures")
    df_lines = pd.read_excel(filepath, sheet_name="Lignes de facture")

    # Convert dates
    df_invoices["Date"] = pd.to_datetime(
        df_invoices["Date"], format="%d/%m/%Y", errors="coerce"
    )
    df_lines["Date"] = pd.to_datetime(
        df_lines["Date"], format="%d/%m/%Y", errors="coerce"
    )

    # Activity categorization based on product codes and titles
    def categorize_activity(row):
        """Determine activity type from invoice line"""
        product_code = str(row.get("Libellé produit", "")).upper()
        title = (
            str(row.get("Titre de la facture", "")).upper()
            if "Titre de la facture" in row
            else ""
        )

        # Consulting
        if (
            product_code.startswith("CNSS")
            or "CONSEIL" in title
            or "MISSION DE CONSEIL" in title
        ):
            return "Consulting"

        # Retail Sales (TISS + Wellness)
        if (
            product_code.startswith("VEN")
            or "VENTES - WELLNESS" in title
            or "VENTES - THE IVORY" in title
            or "TISS" in title
        ):
            return "Retail Sales"

        # Retail Management (Animation commerciale)
        if (
            product_code.startswith("COMANIM")
            or product_code.startswith("COMSOPS")
            or "RETAIL MANAGEMENT" in title
        ):
            return "Retail Management"

        # Other (expenses, discounts, etc.)
        return "Other"

    def extract_location(title):
        """Extract location from invoice title"""
        title_upper = str(title).upper()
        if "(GLH)" in title_upper or "GALERIES LAFAYETTE" in title_upper:
            return "Galeries Lafayette"
        if (
            "(LBM)" in title_upper
            or "LE BON MARCHE" in title_upper
            or "BON MARCHÉ" in title_upper
        ):
            return "Le Bon Marché"
        if "(BHV)" in title_upper:
            return "BHV"
        if "(PH)" in title_upper or "PRINTEMPS" in title_upper:
            return "Printemps"
        if "TISS" in title_upper or "IVORY" in title_upper or "BIARRITZ" in title_upper:
            return "TISS Biarritz"
        return None

    def extract_brand(tiers, title):
        """Extract brand name from customer or title"""
        # Map common clients to brand names
        brand_mapping = {
            "ANINE BING CORP.": "Anine Bing",
            "By Malene Birger A/S": "By Malene Birger",
            "GC GROUP S.P.A": "Gianni Chiarini",
            "RAG AND BONE LLC": "RAG AND BONE",
            "Tribeca Design Studios LLC": "Nili Lotan",
            "NN.07 ApS": "NN07",
            "CAMILLA AND MARC FRANCE PTY LTD": "C&M",
            "Lisa Corti SRL": "Lisa Corti",
            "STAUD, Inc.": "STAUD",
            "Culti Milano S.p.A.": "Culti Milano",
            "LENGER": "Agapée",
            "GALERIES LAFAYETTE HAUSSMANN": "Wellness",
            "Hotel du Palais": "TISS",
            "CALYXIA": "Calyxia",
            "IMPERIAL CLASSIC DIFFUSION": "Bensimon",
            "Sheryl Lowe Designs LLC": "Sheryl Lowe",
            "PLANTAGE RIO INC": "Farm Rio",
        }

        return brand_mapping.get(tiers, tiers)

    # Merge invoice data with lines
    df_merged = df_lines.merge(
        df_invoices[["Identifiant facture", "Titre de la facture", "Date de paiement"]],
        on="Identifiant facture",
        how="left",
        suffixes=("", "_invoice"),
    )

    # Add categorization
    df_merged["activity"] = df_merged.apply(categorize_activity, axis=1)
    df_merged["location"] = df_merged["Titre de la facture"].apply(extract_location)
    df_merged["brand"] = df_merged.apply(
        lambda x: extract_brand(x["Tiers"], x.get("Titre de la facture", "")), axis=1
    )

    # Separate revenues and expenses
    df_revenues = df_merged[
        df_merged["activity"].isin(["Consulting", "Retail Management", "Retail Sales"])
    ].copy()
    df_expenses = df_merged[df_merged["activity"] == "Other"].copy()

    # 1. Revenues by activity
    revenues_by_activity = (
        df_revenues.groupby("activity")
        .agg({"Montant HT": "sum", "Montant TTC": "sum", "TVA": "sum"})
        .reset_index()
    )
    revenues_by_activity.columns = ["activity", "amount_ht", "amount_ttc", "tva"]

    # 2. Revenues by client/brand
    revenues_by_client = (
        df_revenues.groupby(["brand", "Tiers", "activity"])
        .agg({"Montant HT": "sum", "Montant TTC": "sum", "TVA": "sum"})
        .reset_index()
    )
    revenues_by_client.columns = [
        "brand",
        "client",
        "activity",
        "amount_ht",
        "amount_ttc",
        "tva",
    ]
    revenues_by_client = revenues_by_client.sort_values("amount_ht", ascending=False)

    # 3. Revenues by location (only for Retail Management and Retail Sales)
    df_location_revenues = df_revenues[df_revenues["location"].notna()].copy()
    revenues_by_location = (
        df_location_revenues.groupby(["location", "activity"])
        .agg({"Montant HT": "sum", "Montant TTC": "sum", "TVA": "sum"})
        .reset_index()
    )
    revenues_by_location.columns = [
        "location",
        "activity",
        "amount_ht",
        "amount_ttc",
        "tva",
    ]

    # 4. Detailed breakdown
    revenues_detailed = (
        df_revenues.groupby(["activity", "brand", "location"])
        .agg({"Montant HT": "sum", "Montant TTC": "sum", "TVA": "sum"})
        .reset_index()
    )
    revenues_detailed.columns = [
        "activity",
        "brand",
        "location",
        "amount_ht",
        "amount_ttc",
        "tva",
    ]

    return {
        "invoices": df_invoices,
        "invoice_lines": df_lines,
        "merged_data": df_merged,
        "revenues_by_activity": revenues_by_activity,
        "revenues_by_client": revenues_by_client,
        "revenues_by_location": revenues_by_location,
        "revenues_detailed": revenues_detailed,
        "expenses": df_expenses,
    }
