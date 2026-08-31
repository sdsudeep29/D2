import pandas as pd

DRIVERS = [
    "Supply Disruption Risk",
    "Quality Management System",
    "Supplier Cost Competitiveness",
    "Lean Manufacturing Practices",
]


def generate_insight(ranked, weights):
    if ranked.empty:
        return "No supplier data is available."
    winner = ranked.iloc[0]
    second = ranked.iloc[1] if len(ranked) > 1 else None
    parts = [f"{winner['Supplier Name']} is the recommended supplier with a final score of {winner['Final Score']:.2f}/100."]
    ordered = sorted(DRIVERS, key=lambda d: winner[f"Contribution — {d}"], reverse=True)
    parts.append("The largest score contributions come from " + ", ".join(ordered[:2]) + ".")
    weakest = min(DRIVERS, key=lambda d: winner[d])
    parts.append(f"The main relative weakness is {weakest} at {winner[weakest]:.1f}/100.")
    if second is not None:
        margin = winner["Final Score"] - second["Final Score"]
        parts.append(f"The lead over the second-ranked supplier is {margin:.2f} points.")
    return " ".join(parts)


def answer_question(question, ranked, weights):
    q = question.lower().strip()
    if ranked.empty:
        return "Upload supplier data first."
    if "why" in q and ("recommend" in q or "winner" in q or "best" in q):
        return generate_insight(ranked, weights)
    if "best" in q or "top" in q or "recommend" in q:
        r = ranked.iloc[0]
        return f"Recommended supplier: {r['Supplier Name']} with a final score of {r['Final Score']:.2f}/100."
    if "compare" in q or "difference" in q:
        r = ranked.iloc[:2]
        if len(r) == 2:
            return f"{r.iloc[0]['Supplier Name']} leads {r.iloc[1]['Supplier Name']} by {r.iloc[0]['Final Score']-r.iloc[1]['Final Score']:.2f} points."
    if "risk" in q:
        r = ranked.iloc[0]
        return f"The recommended supplier has a Supply Disruption Risk score of {r['Supply Disruption Risk']:.1f}/100. Higher is better in this dashboard's supplier-performance scale."
    if "quality" in q:
        r = ranked.iloc[0]
        return f"The recommended supplier's Quality Management score is {r['Quality Management System']:.1f}/100."
    if "cost" in q:
        r = ranked.iloc[0]
        return f"The recommended supplier's Cost Competitiveness score is {r['Supplier Cost Competitiveness']:.1f}/100."
    if "sustain" in q or "lean" in q:
        r = ranked.iloc[0]
        return f"The recommended supplier's Lean & Sustainability score is {r['Lean Manufacturing Practices']:.1f}/100."
    return generate_insight(ranked, weights)
