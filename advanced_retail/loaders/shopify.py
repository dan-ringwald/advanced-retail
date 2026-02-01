import os

import pandas as pd

root_folder = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(root_folder, "..", "..", "data")


def load_shopify_data() -> dict:
    """
    Load sales data from Shopify export (TISS Biarritz)

    Returns:
        Dictionary containing:
        - 'orders': Full order data
        - 'summary': Aggregated sales summary
        - 'revenue_ht': Net revenue (HT)
        - 'revenue_ttc': Total revenue (TTC)
        - 'tax': Total tax
        - 'cogs': Cost of goods sold (calculated as TTC / 2.5)
    """

    filepath = os.path.join(DATA_DIR, "shopify.xlsx")

    # Load the data (sheet name may vary, use first sheet)
    xl = pd.ExcelFile(filepath)
    sheet_name = xl.sheet_names[0]
    df = pd.read_excel(filepath, sheet_name=sheet_name)

    # Convert date
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")

    # Calculate summary
    total_sales_ttc = df["Total Sales"].sum()
    net_sales_ht = df["Net Sales"].sum()
    total_tax = df["Tax"].sum()
    gross_sales = df["Gross Sales"].sum()
    total_returns = df["Returns"].sum()
    total_discounts = df["Discounts"].sum()

    # Calculate COGS (Cost of Goods Sold)
    # Per documentation: Prix de vente TTC / 2.5 = Prix d'achat HT
    cogs_ht = total_sales_ttc / 2.5

    # Create summary
    summary = pd.DataFrame(
        [
            {
                "location": "TISS Biarritz",
                "activity": "Retail Sales",
                "brand": "TISS HDP",
                "revenue_ttc": total_sales_ttc,
                "revenue_ht": net_sales_ht,
                "tax": total_tax,
                "gross_sales": gross_sales,
                "returns": total_returns,
                "discounts": total_discounts,
                "cogs_ht": cogs_ht,
                "gross_margin_ht": net_sales_ht - cogs_ht,
                "gross_margin_pct": (
                    ((net_sales_ht - cogs_ht) / net_sales_ht * 100)
                    if net_sales_ht != 0
                    else 0
                ),
                "order_count": len(df[df["Gross Sales"] > 0]),
            }
        ]
    )

    # Monthly breakdown
    df["month"] = df["Order Date"].dt.to_period("M")
    monthly = (
        df.groupby("month")
        .agg(
            {
                "Total Sales": "sum",
                "Net Sales": "sum",
                "Tax": "sum",
                "Gross Sales": "sum",
                "Returns": "sum",
                "Discounts": "sum",
            }
        )
        .reset_index()
    )
    monthly["month"] = monthly["month"].astype(str)
    monthly["cogs_ht"] = monthly["Total Sales"] / 2.5
    monthly["gross_margin_ht"] = monthly["Net Sales"] - monthly["cogs_ht"]

    return {
        "orders": df,
        "summary": summary,
        "monthly": monthly,
        "revenue_ht": net_sales_ht,
        "revenue_ttc": total_sales_ttc,
        "tax": total_tax,
        "cogs": cogs_ht,
        "gross_margin": net_sales_ht - cogs_ht,
    }
