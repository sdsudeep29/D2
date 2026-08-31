import pandas as pd
from io import BytesIO

DRIVERS = [
    "Supply Disruption Risk",
    "Quality Management System",
    "Supplier Cost Competitiveness",
    "Lean Manufacturing Practices",
]


def read_workbook(source):
    return pd.ExcelFile(source)


def load_sheet(source, sheet):
    return pd.read_excel(source, sheet_name=sheet)


def load_supplier_data(source):
    return load_sheet(source, "Supplier_Data")


def load_company(source):
    df = load_sheet(source, "Company_Profile")
    if df.empty:
        return {}
    return dict(zip(df.iloc[:, 0].astype(str), df.iloc[:, 1]))


def load_weights(source):
    df = load_sheet(source, "ANP_Driver_Weights")
    if df.empty:
        return {}
    if "Driver" not in df.columns:
        return {}
    col = "Weight" if "Weight" in df.columns else "Weight %"
    vals = {}
    for _, r in df.iterrows():
        try:
            v = float(r[col])
            if col == "Weight %": v /= 100
            vals[str(r["Driver"])] = v
        except Exception:
            pass
    return vals
