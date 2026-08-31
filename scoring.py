import pandas as pd
import numpy as np

DRIVERS = [
    "Supply Disruption Risk",
    "Quality Management System",
    "Supplier Cost Competitiveness",
    "Lean Manufacturing Practices",
]


def normalize_weights(weight_map):
    vals = {k: max(0.0, float(v)) for k, v in weight_map.items()}
    total = sum(vals.values())
    if total == 0:
        return {k: 1.0 / len(vals) for k in vals}
    return {k: v / total for k, v in vals.items()}


def rank_suppliers(df, weights, risk_penalty=0.0, risk_threshold=70.0):
    out = df.copy()
    for d in DRIVERS:
        out[d] = pd.to_numeric(out[d], errors="coerce").fillna(0).clip(0, 100)
    w = normalize_weights(weights)
    for d in DRIVERS:
        out[f"Contribution — {d}"] = out[d] * w[d]
    out["Base Score"] = sum(out[f"Contribution — {d}"] for d in DRIVERS)
    gap = (risk_threshold - out["Supply Disruption Risk"]).clip(lower=0)
    out["Risk Penalty"] = gap * float(risk_penalty)
    out["Final Score"] = (out["Base Score"] - out["Risk Penalty"]).clip(0, 100)
    out["Rank"] = out["Final Score"].rank(ascending=False, method="min").astype(int)
    return out.sort_values(["Final Score", "Base Score"], ascending=False).reset_index(drop=True)


def winner_reason(row, weights):
    contrib = {d: float(row[f"Contribution — {d}"]) for d in DRIVERS}
    strengths = sorted(contrib.items(), key=lambda x: x[1], reverse=True)
    weakest = min(DRIVERS, key=lambda d: float(row[d]))
    return strengths, weakest
