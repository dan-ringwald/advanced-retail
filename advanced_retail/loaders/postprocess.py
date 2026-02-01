# Once each file is loaded separately, some crossed corrections may be needed
# For example Consulting is flagged as Siege allocation. It needs to be corrected

import pandas as pd


def correct_patrice_allocation(
    silae_data: dict, combo_data: dict, pennylane_data: dict
) -> tuple:
    """
    Correct Patrice Lataillade's allocation:
    - Remove him from Siège
    - Allocate him full-time to Consulting
    - Split his time across consulting clients proportional to their revenues

    Args:
        silae_data: Output from load_silae_data()
        combo_data: Output from load_combo_data()
        pennylane_data: Output from load_pennylane_data()

    Returns:
        Tuple of (corrected_silae_data, corrected_combo_data)
    """
    PATRICE_MATRICULE = "00687"

    # Get Patrick's employee name from Silae
    patrice_silae = silae_data["summary"][
        silae_data["summary"]["matricule"] == PATRICE_MATRICULE
    ]
    if patrice_silae.empty:
        print(
            f"WARNING: Could not find Patrick Lataillade (matricule {PATRICE_MATRICULE}) in Silae data"
        )
        return silae_data, combo_data

    patrice_name_silae = patrice_silae["employee_name"].iloc[0]
    patrice_total_cost = patrice_silae["total_cost"].iloc[0]
    patrice_total_hours = patrice_silae["hours_worked"].iloc[0]

    # Find Patrick in Combo data (need to match names)
    # Combo uses format "FirstName LASTNAME", Silae has full name
    # Look for Patrick in combo employee summary
    patrice_combo_name = None
    for emp_name in combo_data["employee_summary"]["employee"].values:
        if "PATRICE" in emp_name.upper() and "LATAILLADE" in emp_name.upper():
            patrice_combo_name = emp_name
            break

    if not patrice_combo_name:
        print(f"WARNING: Could not find Patrick Lataillade in Combo data")
        return silae_data, combo_data

    print(f"\n=== Correcting Patrick Lataillade Allocation ===")
    print(f"Silae name: {patrice_name_silae}")
    print(f"Combo name: {patrice_combo_name}")
    print(f"Total cost: €{patrice_total_cost:,.2f}")
    print(f"Total hours: {patrice_total_hours:.1f}h")

    # Get consulting clients and their revenues from PennyLane
    consulting_revenues = pennylane_data["revenues_by_client"][
        pennylane_data["revenues_by_client"]["activity"] == "Consulting"
    ].copy()

    if consulting_revenues.empty:
        print("WARNING: No consulting revenues found in PennyLane data")
        return silae_data, combo_data

    total_consulting_revenue = consulting_revenues["amount_ht"].sum()

    print(f"\nConsulting clients and revenue allocation:")
    print(f"Total consulting revenue: €{total_consulting_revenue:,.2f}")

    # Calculate prorata allocation for each consulting client
    consulting_revenues["allocation_pct"] = (
        consulting_revenues["amount_ht"] / total_consulting_revenue * 100
    )
    consulting_revenues["allocated_hours"] = (
        consulting_revenues["allocation_pct"] / 100 * patrice_total_hours
    )

    for _, row in consulting_revenues.iterrows():
        print(
            f"  {row['brand']}: €{row['amount_ht']:,.2f} ({row['allocation_pct']:.1f}%) -> {row['allocated_hours']:.1f}h"
        )

    # Remove Patrick's existing entries from combo data
    combo_data_corrected = combo_data.copy()

    # Remove from by_brand
    combo_data_corrected["by_brand"] = combo_data["by_brand"][
        combo_data["by_brand"]["employee"] != patrice_combo_name
    ].copy()

    # Remove from by_location
    combo_data_corrected["by_location"] = combo_data["by_location"][
        combo_data["by_location"]["employee"] != patrice_combo_name
    ].copy()

    # Remove from by_activity
    combo_data_corrected["by_activity"] = combo_data["by_activity"][
        combo_data["by_activity"]["employee"] != patrice_combo_name
    ].copy()

    # Remove from allocation
    combo_data_corrected["allocation"] = combo_data["allocation"][
        combo_data["allocation"]["employee"] != patrice_combo_name
    ].copy()

    # Add new entries for consulting clients
    new_by_brand_rows = []
    new_allocation_rows = []

    for _, client_row in consulting_revenues.iterrows():
        brand_name = client_row["brand"]
        hours = client_row["allocated_hours"]
        pct = client_row["allocation_pct"]

        # For by_brand
        new_by_brand_rows.append(
            {
                "employee": patrice_combo_name,
                "marque_full": f"Consulting - {brand_name}",
                "brand_name": brand_name,
                "location": None,  # Consulting has no specific location
                "activity": "Consulting",
                "hours": hours,
            }
        )

        # For allocation
        new_allocation_rows.append(
            {
                "employee": patrice_combo_name,
                "brand": brand_name,
                "location": None,
                "activity": "Consulting",
                "hours": hours,
                "percentage": pct,
            }
        )

    # Append new rows
    combo_data_corrected["by_brand"] = pd.concat(
        [combo_data_corrected["by_brand"], pd.DataFrame(new_by_brand_rows)],
        ignore_index=True,
    )

    combo_data_corrected["allocation"] = pd.concat(
        [combo_data_corrected["allocation"], pd.DataFrame(new_allocation_rows)],
        ignore_index=True,
    )

    # Update by_activity - remove old, add new
    combo_data_corrected["by_activity"] = pd.concat(
        [
            combo_data_corrected["by_activity"],
            pd.DataFrame(
                [
                    {
                        "employee": patrice_combo_name,
                        "activity": "Consulting",
                        "hours": patrice_total_hours,
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    # Note: We keep employee_summary unchanged as total hours remain the same

    print(f"\n✓ Patrick Lataillade reallocated to Consulting")
    print(
        f"  Total hours allocated: {consulting_revenues['allocated_hours'].sum():.1f}h"
    )
    print("=== End Correction ===\n")

    return silae_data, combo_data_corrected


def apply_all_corrections(
    silae_data: dict, combo_data: dict, pennylane_data: dict, shopify_data: dict
) -> dict:
    """
    Apply all data corrections in sequence.

    Args:
        silae_data: Output from load_silae_data()
        combo_data: Output from load_combo_data()
        pennylane_data: Output from load_pennylane_data()
        shopify_data: Output from load_shopify_data()

    Returns:
        Dictionary with all corrected data sources
    """
    print("\n" + "=" * 60)
    print("APPLYING DATA CORRECTIONS")
    print("=" * 60)

    # Correction 1: Patrick Lataillade allocation
    silae_data, combo_data = correct_patrice_allocation(
        silae_data, combo_data, pennylane_data
    )

    # Future corrections can be added here

    print("=" * 60)
    print("ALL CORRECTIONS APPLIED")
    print("=" * 60 + "\n")

    return silae_data, combo_data, pennylane_data, shopify_data
