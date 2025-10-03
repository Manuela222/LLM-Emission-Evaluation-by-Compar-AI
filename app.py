
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="LLM Green AI Dashboard", layout="wide", page_icon="🧪")

# ---- Styles ----
try:
    with open("assets/styles.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except Exception:
    pass

st.title("🧪 LLM Green AI — Interactive Dashboard")
st.caption("Dataset columns expected: **Prompt**, **Model**, **Model size**, **Answer quality**, **Latency (ms)**, **CO2 (g)**, **Energy (Wh)**.")

# ---- Data loading ----
@st.cache_data(show_spinner=True)
def load_data(xlsx_path: str):
    xls = pd.ExcelFile(xlsx_path)
    df = pd.read_excel(xlsx_path, sheet_name=xls.sheet_names[0])
    # Ensure proper column names
    rename_map = {
        "Prompt": "Prompt",
        "Model": "Model",
        "Model size": "Model size",
        "Answer quality": "Answer quality",
        "Latency": "Latency (ms)",
        "Latency (ms)": "Latency (ms)",
        "CO2 (g)": "CO2 (g)",
        "Energy (Wh)": "Energy (Wh)",
        "Energy": "Energy (Wh)",
        "CO2": "CO2 (g)",
    }
    # Try best-effort renaming if needed
    cols = {c: rename_map.get(c, c) for c in df.columns}
    df = df.rename(columns=cols)

    # Coerce numerics
    for c in ["Prompt", "Answer quality", "Latency (ms)", "CO2 (g)", "Energy (Wh)"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    # Clean categories
    if "Model size" in df.columns:
        df["Model size"] = df["Model size"].astype(str).str.strip().str.lower().map({
            "small": "small", "s": "small",
            "medium": "medium", "m": "medium",
            "large": "large", "l": "large"
        }).fillna(df["Model size"].astype(str))
    return df

default_path = "TP1 Green AI.xlsx"
src = st.sidebar.radio("📦 Data source", ["Default file", "Upload a file"], horizontal=True)
if src == "Upload a file":
    up = st.sidebar.file_uploader("Upload an .xlsx file", type=["xlsx"])
    if up is not None:
        df = load_data(up)
    else:
        st.stop()
else:
    try:
        df = load_data(default_path)
    except Exception as e:
        st.error("Couldn't load the default file. Please upload an .xlsx in the sidebar.")
        st.stop()

if df.empty:
    st.warning("The file appears empty.")
    st.stop()

required_cols = ["Prompt", "Model", "Model size", "Answer quality", "Latency (ms)", "CO2 (g)", "Energy (Wh)"]
missing = [c for c in required_cols if c not in df.columns]
if missing:
    st.error(f"Missing required columns: {missing}")
    st.stop()

# ---- Sidebar filters ----
with st.sidebar:
    st.header("🔎 Filters")
    models = sorted(df["Model"].dropna().astype(str).unique())
    sizes = ["small", "medium", "large"]
    prompts = sorted(pd.Series(df["Prompt"].dropna().astype(int).unique()).tolist()) if df["Prompt"].notna().any() else []

    sel_models = st.multiselect("Models", models, default=models[: min(6, len(models))])
    sel_sizes = st.multiselect("Model sizes", sizes, default=sizes)
    sel_prompts = st.multiselect("Prompts (IDs)", prompts, default=prompts)

    st.subheader("🏁 Trade-off config (for final chart)")
    alpha = st.slider("Weight for Energy", 0.0, 3.0, 1.0, 0.1, help="Higher means Energy matters more (penalizes high Wh).")
    beta  = st.slider("Weight for CO2",    0.0, 3.0, 1.0, 0.1, help="Higher means CO2 matters more (penalizes high grams).")
    gamma = st.slider("Weight for Latency",0.0, 3.0, 1.0, 0.1, help="Higher means Latency matters more (penalizes high ms).")

# ---- Apply filters ----
fdf = df.copy()
if sel_models:
    fdf = fdf[fdf["Model"].astype(str).isin(sel_models)]
if sel_sizes:
    fdf = fdf[fdf["Model size"].astype(str).isin(sel_sizes)]
if sel_prompts:
    # Use astype('Int64') safe compare
    fdf = fdf[fdf["Prompt"].astype("Int64").isin(sel_prompts)]

# ---- KPIs ----
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("Mean Answer Quality", f"{fdf['Answer quality'].mean():.3f}")
with k2:
    st.metric("Median Energy (Wh)", f"{fdf['Energy (Wh)'].median():.3f}")
with k3:
    st.metric("Median CO2 (g)", f"{fdf['CO2 (g)'].median():.3f}")
with k4:
    st.metric("Median Latency (ms)", f"{fdf['Latency (ms)'].median():.2f}")

st.markdown("### 📊 Filtered data")
st.dataframe(fdf, use_container_width=True, hide_index=True)

# ---- Helper: normalized metrics for trade-off ----
def _norm(s):
    s = pd.to_numeric(s, errors="coerce")
    if s.nunique(dropna=True) <= 1:
        return pd.Series(np.ones(len(s)), index=s.index)
    return (s - s.min()) / (s.max() - s.min())

# Composite trade-off score (higher is better):
# quality is beneficial; energy/co2/latency are costs
tmp = fdf.copy()
tmp["q_norm"]   = _norm(tmp["Answer quality"])  # 0..1 high is good
tmp["e_norm"]   = _norm(tmp["Energy (Wh)"])     # 0..1 low is good
tmp["c_norm"]   = _norm(tmp["CO2 (g)"])         # 0..1 low is good
tmp["l_norm"]   = _norm(tmp["Latency (ms)"])    # 0..1 low is good
denom = (alpha*tmp["e_norm"] + beta*tmp["c_norm"] + gamma*tmp["l_norm"]).replace(0, 1e-9)
tmp["tradeoff_score"] = tmp["q_norm"] / denom

# ---- 2x2 Grid layout (as requested) ----
# Top row: left = Quality vs CO2, right = Quality vs Energy
# Bottom row: left = Final best trade-off (by model size), right = Latency comparison
top_left, top_right = st.columns(2)
bottom_left, bottom_right = st.columns(2)

# --- Top Left: Quality vs CO2 (g)
with top_left:
    st.subheader("Quality vs CO₂ (g)")
    fig_q_co2 = px.scatter(
        fdf,
        x="CO2 (g)",
        y="Answer quality",
        color="Model",
        symbol="Model size",
        hover_data=["Model", "Model size", "Prompt", "Latency (ms)", "Energy (Wh)"],
        trendline="ols"
    )
    fig_q_co2.update_layout(xaxis_title="CO₂ (g)", yaxis_title="Answer quality (0–5)")
    st.plotly_chart(fig_q_co2, use_container_width=True)

# --- Top Right: Quality vs Energy (Wh)
with top_right:
    st.subheader("Quality vs Energy (Wh)")
    fig_q_energy = px.scatter(
        fdf,
        x="Energy (Wh)",
        y="Answer quality",
        color="Model",
        symbol="Model size",
        hover_data=["Model", "Model size", "Prompt", "Latency (ms)", "CO2 (g)"],
        trendline="ols"
    )
    fig_q_energy.update_layout(xaxis_title="Energy (Wh)", yaxis_title="Answer quality (0–5)")
    st.plotly_chart(fig_q_energy, use_container_width=True)

# --- Bottom Right: Latency comparison
with bottom_right:
    st.subheader("Latency comparison (ms)")
    # Box plot per model shows distribution across prompts
    fig_latency = px.box(
        fdf,
        x="Model",
        y="Latency (ms)",
        color="Model size",
        points="all",
        hover_data=["Prompt", "Answer quality", "CO2 (g)", "Energy (Wh)"]
    )
    fig_latency.update_layout(xaxis_title="Model", yaxis_title="Latency (ms)")
    st.plotly_chart(fig_latency, use_container_width=True)

# --- Bottom Left: Final “best trade-off” depending on size of the model
with bottom_left:
    st.subheader("Final best trade-off by model size")
    # Aggregate by Model within each size using median tradeoff_score
    agg = tmp.groupby(["Model size", "Model"], dropna=False)["tradeoff_score"].median().reset_index()
    # Within each size, keep the best model
    best = agg.sort_values(["Model size", "tradeoff_score"], ascending=[True, False]).groupby("Model size").head(1).reset_index(drop=True)
    # Bar chart of best per size
    fig_best = px.bar(
        best,
        x="Model size",
        y="tradeoff_score",
        color="Model",
        text="Model",
    )
    fig_best.update_traces(textposition="outside")
    fig_best.update_layout(xaxis_title="Model size", yaxis_title="Trade-off score (↑ better)")
    st.plotly_chart(fig_best, use_container_width=True)
    st.caption("Trade-off score = normalized quality ÷ (α·norm(Energy) + β·norm(CO₂) + γ·norm(Latency)). Adjust α, β, γ in the sidebar.")

st.divider()
st.markdown("#### 🔎 Notes")
st.markdown("- Charts are fully interactive (zoom/pan/hover).")
st.markdown("- Use sidebar filters and weights to explore.")
