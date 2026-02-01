import os

import pandas as pd

root_folder = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(root_folder, "..", "..", "data")


def load_silae_data() -> dict:
    """
    Load comprehensive FP&L data from Silae "Coût Salarial" file

    Returns:
        Dictionary containing:
        - 'summary': DataFrame with gross_salary, total_cost, hours_worked per employee
        - 'base_salary': DataFrame with base salary components
        - 'overtime': DataFrame with overtime/complementary hours
        - 'absences': DataFrame with all absence types
        - 'vacation': DataFrame with vacation days and payments
        - 'bonuses': DataFrame with all bonuses/primes
        - 'hours': DataFrame with hours worked breakdown
    """

    filepath = os.path.join(DATA_DIR, "silae_cs.xlsx")

    # Load without header first to get raw data
    df = pd.read_excel(filepath, header=None)

    # Row 2 (index 2) contains employee names in columns 2 onwards
    employee_row = df.iloc[2, 2:].values
    employees = [emp for emp in employee_row if pd.notna(emp)]

    # Column 1 has the row labels
    label_col = df.iloc[:, 1]

    # Define row mappings for different categories
    row_mappings = {
        # Summary rows
        "Salaire Brut": 32,
        "Coût global": 33,
        "Total heures travaillées": 31,
        # Base salary
        "Salaire de base": 3,
        "Sous-total Salaire de base": 4,
        # Overtime
        "HC10 - Heures complémentaires 10%": 5,
        "HC25 - Heures complémentaires 25%": 6,
        "Sous-total Heures hors contrat": 7,
        # Absences
        "Absence non rémunérée (non autorisée)": 8,
        "Absence pour sortie": 9,
        "Congé sans solde": 10,
        "Absence pour entrée": 11,
        "Absence non rémunérée (autorisée)": 12,
        "Maladie non professionnelle": 13,
        "Temps partiel thérapeutique (MNP)": 14,
        "Absence pour entrée/sortie": 15,
        "Absence rémunérée": 16,
        "Sous-total Absences": 17,
        # Vacation
        "Congés payés pris (j)": 18,
        "Congés payés acquis (j)": 19,
        "Congés payés": 20,
        "Indemnités de congés payés": 21,
        "Indemnité compensatrice de congés payés": 22,
        # Bonuses
        "Majoration Dimanche 50%": 23,
        "Indemnité de précarité": 24,
        "Prime Objectif": 25,
        "Prime cooptation": 26,
        "Prime d'impatriation": 27,
        "Sous-total Primes": 28,
        # Hours
        "Heures normales travaillées": 29,
        "Heures majorées travaillées": 30,
    }

    def extract_row_data(row_idx: int, employee_list: list) -> list:
        """Extract data for a specific row across all employees"""
        values = []
        for i in range(len(employee_list)):
            col_idx = i + 2  # Employee data starts at column 2
            value = df.iloc[row_idx, col_idx]
            values.append(value if pd.notna(value) else 0)
        return values

    # Build summary DataFrame
    summary_df = pd.DataFrame(
        {
            "employee": employees,
            "gross_salary": extract_row_data(row_mappings["Salaire Brut"], employees),
            "total_cost": extract_row_data(row_mappings["Coût global"], employees),
            "hours_worked": extract_row_data(
                row_mappings["Total heures travaillées"], employees
            ),
        }
    )

    # Add matricule and employee_name
    summary_df["employee"] = summary_df["employee"].astype(str)
    summary_df["matricule"] = summary_df["employee"].str.extract(r"^(\d+)")[0]
    summary_df["employee_name"] = summary_df["employee"].str.replace(
        r"^\d+\s+", "", regex=True
    )

    # Build base salary DataFrame
    base_salary_df = pd.DataFrame(
        {
            "employee": employees,
            "base_salary": extract_row_data(row_mappings["Salaire de base"], employees),
            "base_salary_subtotal": extract_row_data(
                row_mappings["Sous-total Salaire de base"], employees
            ),
        }
    )
    base_salary_df["employee_name"] = summary_df["employee_name"].values
    base_salary_df["matricule"] = summary_df["matricule"].values

    # Build overtime DataFrame
    overtime_df = pd.DataFrame(
        {
            "employee": employees,
            "overtime_10pct": extract_row_data(
                row_mappings["HC10 - Heures complémentaires 10%"], employees
            ),
            "overtime_25pct": extract_row_data(
                row_mappings["HC25 - Heures complémentaires 25%"], employees
            ),
            "overtime_total": extract_row_data(
                row_mappings["Sous-total Heures hors contrat"], employees
            ),
        }
    )
    overtime_df["employee_name"] = summary_df["employee_name"].values
    overtime_df["matricule"] = summary_df["matricule"].values

    # Build absences DataFrame
    absences_df = pd.DataFrame(
        {
            "employee": employees,
            "absence_non_paid_unauthorized": extract_row_data(
                row_mappings["Absence non rémunérée (non autorisée)"], employees
            ),
            "absence_exit": extract_row_data(
                row_mappings["Absence pour sortie"], employees
            ),
            "unpaid_leave": extract_row_data(
                row_mappings["Congé sans solde"], employees
            ),
            "absence_entry": extract_row_data(
                row_mappings["Absence pour entrée"], employees
            ),
            "absence_non_paid_authorized": extract_row_data(
                row_mappings["Absence non rémunérée (autorisée)"], employees
            ),
            "sick_leave": extract_row_data(
                row_mappings["Maladie non professionnelle"], employees
            ),
            "therapeutic_part_time": extract_row_data(
                row_mappings["Temps partiel thérapeutique (MNP)"], employees
            ),
            "absence_entry_exit": extract_row_data(
                row_mappings["Absence pour entrée/sortie"], employees
            ),
            "paid_absence": extract_row_data(
                row_mappings["Absence rémunérée"], employees
            ),
            "absences_total": extract_row_data(
                row_mappings["Sous-total Absences"], employees
            ),
        }
    )
    absences_df["employee_name"] = summary_df["employee_name"].values
    absences_df["matricule"] = summary_df["matricule"].values

    # Build vacation DataFrame
    vacation_df = pd.DataFrame(
        {
            "employee": employees,
            "vacation_days_taken": extract_row_data(
                row_mappings["Congés payés pris (j)"], employees
            ),
            "vacation_days_accrued": extract_row_data(
                row_mappings["Congés payés acquis (j)"], employees
            ),
            "vacation_pay": extract_row_data(row_mappings["Congés payés"], employees),
            "vacation_allowance": extract_row_data(
                row_mappings["Indemnités de congés payés"], employees
            ),
            "vacation_compensation": extract_row_data(
                row_mappings["Indemnité compensatrice de congés payés"], employees
            ),
        }
    )
    vacation_df["employee_name"] = summary_df["employee_name"].values
    vacation_df["matricule"] = summary_df["matricule"].values

    # Build bonuses DataFrame
    bonuses_df = pd.DataFrame(
        {
            "employee": employees,
            "sunday_premium": extract_row_data(
                row_mappings["Majoration Dimanche 50%"], employees
            ),
            "precarity_allowance": extract_row_data(
                row_mappings["Indemnité de précarité"], employees
            ),
            "objective_bonus": extract_row_data(
                row_mappings["Prime Objectif"], employees
            ),
            "cooptation_bonus": extract_row_data(
                row_mappings["Prime cooptation"], employees
            ),
            "impatriation_bonus": extract_row_data(
                row_mappings["Prime d'impatriation"], employees
            ),
            "bonuses_total": extract_row_data(
                row_mappings["Sous-total Primes"], employees
            ),
        }
    )
    bonuses_df["employee_name"] = summary_df["employee_name"].values
    bonuses_df["matricule"] = summary_df["matricule"].values

    # Build hours DataFrame
    hours_df = pd.DataFrame(
        {
            "employee": employees,
            "normal_hours": extract_row_data(
                row_mappings["Heures normales travaillées"], employees
            ),
            "premium_hours": extract_row_data(
                row_mappings["Heures majorées travaillées"], employees
            ),
            "total_hours": extract_row_data(
                row_mappings["Total heures travaillées"], employees
            ),
        }
    )
    hours_df["employee_name"] = summary_df["employee_name"].values
    hours_df["matricule"] = summary_df["matricule"].values

    return {
        "summary": summary_df,
        "base_salary": base_salary_df,
        "overtime": overtime_df,
        "absences": absences_df,
        "vacation": vacation_df,
        "bonuses": bonuses_df,
        "hours": hours_df,
    }
