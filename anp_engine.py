import numpy as np
import pandas as pd

DRIVERS = [
    "Supply Disruption Risk",
    "Quality Management System",
    "Supplier Cost Competitiveness",
    "Lean Manufacturing Practices",
]
PAIR_CODES = ["A1", "A2", "A3", "A4", "A5", "A6"]
PAIR_MAP = {
    "A1": (0, 1, "Supply Disruption Risk", "Quality Management System"),
    "A2": (0, 2, "Supply Disruption Risk", "Supplier Cost Competitiveness"),
    "A3": (0, 3, "Supply Disruption Risk", "Lean Manufacturing Practices"),
    "A4": (1, 2, "Quality Management System", "Supplier Cost Competitiveness"),
    "A5": (1, 3, "Quality Management System", "Lean Manufacturing Practices"),
    "A6": (2, 3, "Supplier Cost Competitiveness", "Lean Manufacturing Practices"),
}

# RI table; n=4 -> 0.90
RI = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}


def directional_to_saaty(value):
    """Convert project scale -9..+9 to positive reciprocal ratio.

    +k = left factor is k times more important.
    -k = right factor is k times more important -> 1/k.
     0 = equal -> 1.
    """
    x = float(value)
    if np.isnan(x) or x == 0:
        return 1.0
    k = min(abs(x), 9.0)
    return k if x > 0 else 1.0 / k


def build_matrix_from_row(row):
    m = np.ones((4, 4), dtype=float)
    for code in PAIR_CODES:
        i, j, _, _ = PAIR_MAP[code]
        v = directional_to_saaty(row[code])
        m[i, j] = v
        m[j, i] = 1.0 / v
    return m


def aggregate_expert_matrix(df):
    """Aggregate reciprocal matrices using element-wise geometric mean."""
    matrices = []
    for _, row in df[PAIR_CODES].apply(pd.to_numeric, errors="coerce").dropna().iterrows():
        matrices.append(build_matrix_from_row(row))
    if not matrices:
        return np.eye(4), 0
    stack = np.stack(matrices)
    # Positive matrices only; geometric mean is standard for group AHP/ANP judgments.
    agg = np.exp(np.mean(np.log(stack), axis=0))
    np.fill_diagonal(agg, 1.0)
    return agg, len(matrices)


def priority_vector(matrix):
    vals, vecs = np.linalg.eig(matrix)
    idx = int(np.argmax(vals.real))
    lam = float(vals[idx].real)
    vec = np.abs(vecs[:, idx].real)
    vec = vec / vec.sum()
    return vec, lam


def consistency(matrix):
    n = matrix.shape[0]
    weights, lam = priority_vector(matrix)
    ci = (lam - n) / (n - 1) if n > 2 else 0.0
    ri = RI.get(n, 0.0)
    cr = ci / ri if ri else 0.0
    return {"weights": weights, "lambda_max": lam, "CI": ci, "CR": cr, "consistent": cr < 0.10}


def calculate_core_anp(expert_df):
    matrix, n = aggregate_expert_matrix(expert_df)
    result = consistency(matrix)
    weights = pd.DataFrame({"Driver": DRIVERS, "Weight": result["weights"]})
    weights["Weight %"] = weights["Weight"] * 100
    weights["Rank"] = weights["Weight"].rank(ascending=False, method="min").astype(int)
    return {
        "matrix": matrix,
        "n_experts": n,
        "weights": weights.sort_values("Rank"),
        "lambda_max": result["lambda_max"],
        "CI": result["CI"],
        "CR": result["CR"],
        "consistent": result["consistent"],
    }


def calculate_sector_anp(expert_df):
    outputs = []
    if "Sector" not in expert_df.columns:
        return pd.DataFrame()
    for sector, sub in expert_df.groupby("Sector"):
        try:
            r = calculate_core_anp(sub)
            for _, row in r["weights"].iterrows():
                outputs.append({
                    "Sector": sector,
                    "Experts": r["n_experts"],
                    "Driver": row["Driver"],
                    "Weight %": row["Weight %"],
                    "Rank": row["Rank"],
                    "CR": r["CR"],
                })
        except Exception:
            continue
    return pd.DataFrame(outputs)
