import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

from modules.anp_engine import calculate_core_anp, calculate_sector_anp, DRIVERS as ANP_DRIVERS
from modules.scoring import rank_suppliers, normalize_weights
from modules.ai_assistant import answer_question, generate_insight

st.set_page_config(page_title="AI-ANP Supplier Decision Support", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

# ---------- industrial styling ----------
st.markdown("""
<style>
:root { --bg:#06182a; --panel:#0b2239; --panel2:#0d2944; --line:#183d60; --text:#edf6ff; --muted:#91a8bd; --blue:#2e8cff; --green:#20c96b; --orange:#ff9f1a; --purple:#9b5de5; }
.stApp { background: radial-gradient(circle at 75% 10%, #0c2947 0%, #06182a 45%, #04111e 100%); color:var(--text); }
section[data-testid="stSidebar"] { background:#041426; border-right:1px solid var(--line); }
section[data-testid="stSidebar"] * { color:#e8f2fb !important; }
.block-container { padding-top:1.3rem; max-width: 1500px; }
h1,h2,h3 { color:var(--text) !important; }
.small-muted { color:var(--muted); font-size:.85rem; }
.kpi { background:linear-gradient(145deg,#0d2944,#081c30); border:1px solid #1a4163; border-radius:9px; padding:16px 18px; min-height:110px; box-shadow:0 8px 25px rgba(0,0,0,.18); }
.kpi-label { color:#9eb3c7; font-size:.78rem; text-transform:uppercase; letter-spacing:.06em; }
.kpi-value { font-size:1.55rem; font-weight:750; margin-top:8px; }
.kpi-green { color:#20c96b; } .kpi-blue { color:#3ca1ff; } .kpi-orange { color:#ffae2e; } .kpi-purple { color:#b47cff; }
.section { background:linear-gradient(145deg,#0b2239,#081c30); border:1px solid #173a5a; border-radius:10px; padding:18px; margin:10px 0; }
.insight { background:#0a2035; border:1px solid #194261; border-left:4px solid #2e8cff; padding:14px 16px; border-radius:8px; margin:8px 0; }
.badge { display:inline-block; padding:4px 9px; border-radius:20px; font-size:.75rem; font-weight:700; background:#123553; color:#9fcaff; }
</style>
""", unsafe_allow_html=True)

DATA_DIR = ROOT / "data"
DEFAULT_INPUT = DATA_DIR / "AI_ANP_Dashboard_Input_Template.xlsx"
PILOT_XLSX = DATA_DIR / "ANP_PILOT_RESPONSES_50_RESPONDENTS.xlsx"

DRIVERS = ANP_DRIVERS

@st.cache_data(show_spinner=False)
def read_excel_bytes(raw_bytes):
    return pd.ExcelFile(raw_bytes)

@st.cache_data(show_spinner=False)
def load_sheet_bytes(raw_bytes, sheet):
    return pd.read_excel(raw_bytes, sheet_name=sheet)


def get_workbook_bytes(uploaded):
    if uploaded is not None:
        return uploaded.getvalue()
    if DEFAULT_INPUT.exists():
        return DEFAULT_INPUT.read_bytes()
    return None


def find_supplier_columns(df):
    return all(d in df.columns for d in DRIVERS)


def metric_card(label, value, cls="kpi-blue"):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value {cls}">{value}</div></div>', unsafe_allow_html=True)

# ---------- Sidebar ----------
st.sidebar.markdown("# ◈ COMPANY LOGO")
st.sidebar.caption("AI-ANP SUPPLIER INTELLIGENCE")
st.sidebar.markdown("---")
st.sidebar.subheader("Data Source")
upload = st.sidebar.file_uploader("Upload Excel input", type=["xlsx"])
if upload:
    st.sidebar.success("Excel workbook loaded")
else:
    st.sidebar.info("Using included Excel template")

st.sidebar.markdown("### Navigation")
page = st.sidebar.radio("", ["Overview", "ANP Framework", "Supplier Comparison", "Supplier Ranking", "Sensitivity Analysis", "AI Assistant", "Data Management", "Reports"], label_visibility="collapsed")

raw_bytes = get_workbook_bytes(upload)
if raw_bytes is None:
    st.error("No Excel input workbook found.")
    st.stop()

try:
    xl = read_excel_bytes(raw_bytes)
except Exception as e:
    st.error(f"Unable to read workbook: {e}")
    st.stop()

# load optional sheets safely
sheets = set(xl.sheet_names)
def sheet(name):
    if name not in sheets:
        return pd.DataFrame()
    return load_sheet_bytes(raw_bytes, name)

company = sheet("Company_Profile")
suppliers = sheet("Supplier_Data")
weights_sheet = sheet("ANP_Driver_Weights")
expert = sheet("ANP_Expert_Responses")
interdep = sheet("Interdependencies")
comments = sheet("Expert_Comments")

# pilot response fallback for ANP analysis
if expert.empty and PILOT_XLSX.exists():
    try:
        pilot = pd.ExcelFile(PILOT_XLSX)
        expert = pd.read_excel(PILOT_XLSX, sheet_name="Raw Pilot Responses", header=3)
    except Exception:
        pass

# ---------- header ----------
company_name = "ABC Manufacturing"
industry = "Automotive"
period = "Current Evaluation"
if not company.empty and company.shape[1] >= 2:
    cdict = dict(zip(company.iloc[:,0].astype(str), company.iloc[:,1]))
    company_name = str(cdict.get("Company", cdict.get("Company Name", company_name)))
    industry = str(cdict.get("Industry", industry))
    period = str(cdict.get("Evaluation Period", period))

st.markdown(f"# AI-ANP Supplier Decision Support System")
st.caption(f"Sustainable Supplier Selection for Indian Manufacturing  •  {company_name}  •  {industry}  •  {period}")

# ---------- calculate ANP ----------
anp_result = None
if all(c in expert.columns for c in ["A1","A2","A3","A4","A5","A6"]):
    try:
        anp_result = calculate_core_anp(expert)
    except Exception:
        anp_result = None

# weights: workbook active weights > calculated ANP > equal
if not weights_sheet.empty and "Driver" in weights_sheet.columns:
    wc = "Weight" if "Weight" in weights_sheet.columns else ("Weight %" if "Weight %" in weights_sheet.columns else None)
    if wc:
        base_weights = {}
        for _, r in weights_sheet.iterrows():
            try:
                v = float(r[wc]); v = v/100 if wc == "Weight %" else v
                base_weights[str(r["Driver"])] = v
            except Exception: pass
    else: base_weights = {}
else:
    base_weights = {}
if not base_weights and anp_result:
    base_weights = dict(zip(anp_result["weights"]["Driver"], anp_result["weights"]["Weight"]))
if not base_weights:
    base_weights = {d: .25 for d in DRIVERS}
base_weights = normalize_weights({d: base_weights.get(d,0) for d in DRIVERS})

# Sidebar company-specific priorities
st.sidebar.markdown("---")
st.sidebar.subheader("Company Priorities")
mode = st.sidebar.selectbox("Weight source", ["ANP / Excel", "Manual company priorities"])
if mode == "Manual company priorities":
    raw_w = {d: st.sidebar.slider(d, 0.0, 100.0, float(base_weights[d]*100), 1.0) for d in DRIVERS}
    active_weights = normalize_weights(raw_w)
else:
    active_weights = base_weights
st.sidebar.caption("Normalized active weights")
for d in DRIVERS:
    st.sidebar.write(f"{d}: **{active_weights[d]:.1%}**")

risk_penalty = st.sidebar.slider("Risk penalty", 0.0, 1.0, 0.20, 0.05)

# supplier validation
if not suppliers.empty and find_supplier_columns(suppliers):
    ranked = rank_suppliers(suppliers, active_weights, risk_penalty=risk_penalty)
else:
    ranked = pd.DataFrame()

# ---------- pages ----------
if page == "Overview":
    if ranked.empty:
        st.warning("Supplier_Data is missing or does not contain all four driver columns.")
    else:
        winner = ranked.iloc[0]
        c = st.columns(5)
        with c[0]: metric_card("Recommended Supplier", winner["Supplier Name"], "kpi-green")
        with c[1]: metric_card("Overall Score", f"{winner['Final Score']:.2f} / 100", "kpi-blue")
        with c[2]: metric_card("Suppliers Evaluated", len(ranked), "kpi-purple")
        with c[3]: metric_card("Evaluation Criteria", "4 Drivers", "kpi-orange")
        with c[4]: metric_card("ANP Status", "Valid" if anp_result and anp_result["consistent"] else "Review", "kpi-green" if anp_result and anp_result["consistent"] else "kpi-orange")

        left, right = st.columns([1.2, 1])
        with left:
            st.markdown('<div class="section"><h3>Supplier Performance Overview</h3></div>', unsafe_allow_html=True)
            fig = go.Figure()
            theta = DRIVERS + [DRIVERS[0]]
            for _, r in ranked.iterrows():
                vals = [r[d] for d in DRIVERS] + [r[DRIVERS[0]]]
                fig.add_trace(go.Scatterpolar(r=vals, theta=theta, fill="none", name=str(r["Supplier Name"])))
            fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0,100], gridcolor="#27445e"), angularaxis=dict(gridcolor="#27445e"), bgcolor="#0b2239"), paper_bgcolor="#0b2239", font_color="#edf6ff", margin=dict(l=30,r=30,t=30,b=30), legend=dict(orientation="h"))
            st.plotly_chart(fig, use_container_width=True)
        with right:
            st.markdown('<div class="section"><h3>Overall Supplier Ranking</h3></div>', unsafe_allow_html=True)
            fig = px.bar(ranked, x="Supplier Name", y="Final Score", text="Final Score", range_y=[0,100])
            fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
            fig.update_layout(paper_bgcolor="#0b2239", plot_bgcolor="#0b2239", font_color="#edf6ff", yaxis_gridcolor="#27445e")
            st.plotly_chart(fig, use_container_width=True)

        left, right = st.columns([1.3, .7])
        with left:
            st.markdown('<div class="section"><h3>Supplier Performance Matrix</h3></div>', unsafe_allow_html=True)
            disp = ranked[["Rank","Supplier Name"] + DRIVERS + ["Base Score","Risk Penalty","Final Score"]].copy()
            st.dataframe(disp.style.format({d:"{:.1f}" for d in DRIVERS} | {"Base Score":"{:.2f}","Risk Penalty":"{:.2f}","Final Score":"{:.2f}"}), use_container_width=True, hide_index=True)
        with right:
            st.markdown('<div class="section"><h3>Driver Weights (ANP)</h3></div>', unsafe_allow_html=True)
            wf = pd.DataFrame({"Driver": list(active_weights), "Weight": list(active_weights.values())})
            fig = px.pie(wf, names="Driver", values="Weight", hole=.58)
            fig.update_layout(paper_bgcolor="#0b2239", font_color="#edf6ff", showlegend=True, legend=dict(font=dict(size=10)))
            st.plotly_chart(fig, use_container_width=True)

        st.markdown('<div class="section"><h3>Key Insights</h3></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="insight"><b>Top performer:</b> {winner["Supplier Name"]} leads with {winner["Final Score"]:.2f}/100.</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="insight"><b>Primary strategic driver:</b> {max(active_weights, key=active_weights.get)} at {max(active_weights.values()):.1%} weight.</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="insight"><b>AI-style recommendation:</b> {generate_insight(ranked, active_weights)}</div>', unsafe_allow_html=True)

elif page == "ANP Framework":
    st.header("ANP Framework")
    st.write("The calculation engine converts the project's directional -9…+9 pairwise judgments into reciprocal Saaty ratios, aggregates experts by geometric mean, and calculates the principal priority vector and consistency ratio.")
    if anp_result:
        a,b,c,d = st.columns(4)
        with a: metric_card("Experts Used", anp_result["n_experts"], "kpi-blue")
        with b: metric_card("λ max", f"{anp_result['lambda_max']:.4f}", "kpi-purple")
        with c: metric_card("Consistency Index", f"{anp_result['CI']:.4f}", "kpi-orange")
        with d: metric_card("Consistency Ratio", f"{anp_result['CR']:.4f}", "kpi-green" if anp_result["consistent"] else "kpi-orange")
        st.subheader("Core Driver Weights")
        st.dataframe(anp_result["weights"].style.format({"Weight":"{:.4f}","Weight %":"{:.2f}%"}), use_container_width=True, hide_index=True)
        st.subheader("Aggregated Pairwise Matrix")
        st.dataframe(pd.DataFrame(anp_result["matrix"], index=DRIVERS, columns=DRIVERS).round(4), use_container_width=True)
        st.info("CR < 0.10 is treated as acceptable for this implementation. The pilot workbook is test data and should be replaced by final expert responses before reporting empirical results.")
        sec = calculate_sector_anp(expert)
        if not sec.empty:
            st.subheader("Sector-wise ANP Weights")
            st.dataframe(sec.style.format({"Weight %":"{:.2f}%","CR":"{:.4f}"}), use_container_width=True, hide_index=True)
    else:
        st.warning("A1–A6 pairwise columns were not found. Add the six core-driver pairwise columns to ANP_Expert_Responses to calculate ANP automatically.")

elif page == "Supplier Comparison":
    st.header("Supplier Comparison")
    if ranked.empty:
        st.warning("No valid supplier dataset found.")
    else:
        names = ranked["Supplier Name"].tolist()
        selected = st.multiselect("Select suppliers", names, default=names[:min(4,len(names))])
        sub = ranked[ranked["Supplier Name"].isin(selected)]
        if not sub.empty:
            long = sub.melt(id_vars=["Supplier Name"], value_vars=DRIVERS, var_name="Driver", value_name="Score")
            fig = px.bar(long, x="Driver", y="Score", color="Supplier Name", barmode="group", range_y=[0,100])
            fig.update_layout(paper_bgcolor="#0b2239", plot_bgcolor="#0b2239", font_color="#edf6ff", yaxis_gridcolor="#27445e")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(sub[["Supplier Name"]+DRIVERS+["Base Score","Risk Penalty","Final Score","Rank"]].style.format({d:"{:.1f}" for d in DRIVERS} | {"Base Score":"{:.2f}","Risk Penalty":"{:.2f}","Final Score":"{:.2f}"}), use_container_width=True, hide_index=True)

elif page == "Supplier Ranking":
    st.header("Supplier Ranking")
    if ranked.empty:
        st.warning("Upload/complete Supplier_Data first.")
    else:
        st.dataframe(ranked[["Rank","Supplier ID","Supplier Name","Industry"] + DRIVERS + ["Base Score","Risk Penalty","Final Score"]].style.format({d:"{:.1f}" for d in DRIVERS} | {"Base Score":"{:.2f}","Risk Penalty":"{:.2f}","Final Score":"{:.2f}"}), use_container_width=True, hide_index=True)
        st.download_button("Download Ranking CSV", ranked.to_csv(index=False).encode("utf-8"), "supplier_ranking.csv", "text/csv")

elif page == "Sensitivity Analysis":
    st.header("Sensitivity / What-If Analysis")
    if suppliers.empty or not find_supplier_columns(suppliers):
        st.warning("Supplier_Data is required.")
    else:
        st.write("Change one strategic weight and observe whether the recommended supplier changes.")
        driver = st.selectbox("Driver to vary", DRIVERS, index=0)
        start = st.slider("Start weight %", 0, 100, int(active_weights[driver]*100), 5)
        end = st.slider("End weight %", start, 100, min(100, start+40), 5)
        rows=[]
        for val in range(start, end+1, 5):
            remaining = 100-val
            others=[d for d in DRIVERS if d!=driver]
            other_total=sum(active_weights[d] for d in others)
            w={driver:val/100}
            for d in others:
                w[d]=(active_weights[d]/other_total)*remaining/100 if other_total else remaining/100/len(others)
            r=rank_suppliers(suppliers,w,risk_penalty)
            rows.append({"Changed Weight %":val,"Winner":r.iloc[0]["Supplier Name"],"Winner Score":r.iloc[0]["Final Score"]})
        sens=pd.DataFrame(rows)
        fig=px.line(sens,x="Changed Weight %",y="Winner Score",markers=True,hover_data=["Winner"])
        fig.update_layout(paper_bgcolor="#0b2239", plot_bgcolor="#0b2239", font_color="#edf6ff", yaxis_gridcolor="#27445e")
        st.plotly_chart(fig,use_container_width=True)
        st.dataframe(sens,use_container_width=True,hide_index=True)

elif page == "AI Assistant":
    st.header("AI Supplier Intelligence Assistant")
    st.caption("The built-in assistant is deterministic and grounded only in the dashboard's calculated results. It does not invent supplier facts.")
    if ranked.empty:
        st.warning("Load valid supplier data first.")
    else:
        st.markdown('<div class="section"><b>Try:</b> Why is the recommended supplier best? · Compare the top suppliers · What is the main risk? · How strong is quality?</div>', unsafe_allow_html=True)
        q=st.text_input("Ask about the current supplier decision")
        if st.button("Analyse") and q:
            st.success(answer_question(q, ranked, active_weights))
        st.subheader("Automatic Recommendation")
        st.info(generate_insight(ranked,active_weights))

elif page == "Data Management":
    st.header("Data Management")
    st.write("The dashboard is Excel-driven. Replace the template data with validated company/supplier inputs without changing the application code.")
    st.subheader("Workbook sheets")
    st.dataframe(pd.DataFrame({"Sheet":sorted(sheets)}),use_container_width=True,hide_index=True)
    if not suppliers.empty:
        st.subheader("Supplier Data Preview")
        st.dataframe(suppliers.head(20),use_container_width=True,hide_index=True)
    if not expert.empty:
        st.subheader("Expert Data Preview")
        st.dataframe(expert.head(10),use_container_width=True,hide_index=True)
    st.download_button("Download Excel Template", DEFAULT_INPUT.read_bytes() if DEFAULT_INPUT.exists() else b"", "AI_ANP_Dashboard_Input_Template.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

elif page == "Reports":
    st.header("Reports")
    if ranked.empty:
        st.warning("No supplier ranking available.")
    else:
        winner=ranked.iloc[0]
        report = f"""AI-ANP SUPPLIER EVALUATION REPORT\n\nCompany: {company_name}\nIndustry: {industry}\nEvaluation Period: {period}\n\nRecommended Supplier: {winner['Supplier Name']}\nFinal Score: {winner['Final Score']:.2f}/100\n\nActive ANP/Company Weights:\n"""
        for d in DRIVERS: report += f"- {d}: {active_weights[d]:.2%}\n"
        report += "\nSupplier Ranking:\n"
        for _,r in ranked.iterrows(): report += f"{int(r['Rank'])}. {r['Supplier Name']} — {r['Final Score']:.2f}\n"
        st.text_area("Report Preview",report,height=420)
        st.download_button("Download Report TXT",report.encode("utf-8"),"supplier_evaluation_report.txt","text/plain")

st.markdown("---")
st.caption("AI-ANP Supplier Decision Support System • Research / prototype use • Validate with real supplier data before operational procurement decisions")
