# AI-ANP Supplier Decision Support Dashboard

Industrial-style Streamlit dashboard for the dissertation framework:

**42 papers → 48 criteria → 20 variables → 4 strategic drivers → expert ANP validation → supplier evaluation → AI-assisted recommendation.**

## Included

- Dark industrial Streamlit UI inspired by the supplied dashboard reference.
- Excel-driven company, supplier and ANP inputs.
- Core-driver ANP engine using the pilot questionnaire's A1–A6 pairwise comparisons.
- Saaty conversion from the project's -9…+9 directional scale.
- Geometric-mean aggregation of expert pairwise judgments.
- Principal-eigenvector priority weights.
- Consistency Index and Consistency Ratio (RI=0.90 for n=4).
- Supplier scoring and ranking.
- Company-specific priority override.
- Supplier comparison and contribution charts.
- Sensitivity / what-if analysis.
- Sector-wise expert ANP analysis.
- Expert-comment review.
- Downloadable ranking results.
- Optional LLM assistant hook; the dashboard works without an API key using a deterministic explanation engine.

## Data policy for the dissertation

The supplied pilot workbook is explicitly labelled pilot/test data. It must not be presented as final empirical validation. The app labels pilot-derived weights accordingly.

The supplied pilot responses contain six core-driver pairwise questions (A1–A6), eight selected sub-criteria comparisons (B1–B8), four interdependency questions (C1–C4), and driver ranking questions. The pilot file does **not** contain a complete 16-subcriteria pairwise network, so this package does not fabricate one.

## Excel workflow

Open `data/AI_ANP_Dashboard_Input_Template.xlsx`.

Fill/replace:

1. `Company_Profile`
2. `Supplier_Data`
3. `ANP_Driver_Weights` (or use `ANP_Pairwise_4x4` to calculate weights)
4. `Subcriteria_Weights` if you want subcriteria-level display
5. `Interdependencies` if available

The app can calculate the 4-driver ANP weights directly from `ANP_Expert_Responses` if the A1–A6 columns follow the included mapping.

### Supplier_Data minimum columns

- Supplier ID
- Supplier Name
- Industry
- Supply Disruption Risk
- Quality Management System
- Supplier Cost Competitiveness
- Lean Manufacturing Practices

All driver scores are expected on **0–100**, where higher is better.

Optional supplier fields can be added; the app will ignore unknown columns safely.

## Run

### Windows PowerShell

```powershell
cd AI_ANP_Supplier_Dashboard_GitHub
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

### macOS/Linux

```bash
cd AI_ANP_Supplier_Dashboard_GitHub
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## GitHub

```bash
git init
git add .
git commit -m "Initial AI-ANP supplier dashboard"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

## Streamlit Cloud

1. Push this folder to GitHub.
2. Create a Streamlit Community Cloud app.
3. Select `app.py` as the entry point.
4. Deploy.

No secrets are required for the core dashboard.

## Optional LLM assistant

The core assistant is deterministic and uses only dashboard calculations. If you later want an external LLM, add your provider integration in `modules/ai_assistant.py` and keep the calculation engine independent from the LLM.

## Methodological warning

The system is a **decision-support and recommendation model**, not a trained predictive ML model. A genuine predictive ML layer should only be added after historical supplier outcomes are collected (e.g., supplier selected, actual cost, defect rate, OTIF, disruption incidents, recovery time, sustainability outcomes).
