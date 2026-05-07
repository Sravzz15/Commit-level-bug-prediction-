import streamlit as st
import sys, os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from utils.predictor import predict, NUMERIC_FEATURES, FEATURE_DESCRIPTIONS
from datetime import datetime

try:
    import pandas as pd
    PANDAS_OK = True
except ImportError:
    PANDAS_OK = False

REQUIRED_COLS = NUMERIC_FEATURES + ["commit_message"]

SAMPLE_CSV = (
    "la,ld,nf,nd,ns,ent,ndev,age,aexp,arexp,asexp,commit_message\n"
    "15,5,1,1,1,0.30,2,30.0,400,200.0,350.0,fix: correct off-by-one error\n"
    "850,200,18,6,3,4.20,12,95.0,120,80.0,140.0,feat: new payment gateway integration\n"
    "40,10,3,2,2,1.10,5,200.0,50,30.0,60.0,hotfix: patch null pointer exception\n"
    "5,2,1,1,1,0.10,1,10.0,600,400.0,500.0,docs: update README\n"
    "300,120,8,4,2,2.50,8,50.0,200,150.0,250.0,refactor: restructure auth module\n"
)


def render():
    st.markdown("""
    <div class='main-header'>
        <h1>📂 Batch Predict</h1>
        <p>Upload a CSV of commits and get predictions for all of them at once.</p>
    </div>
    """, unsafe_allow_html=True)

    if not PANDAS_OK:
        st.error("❌ pandas not installed. Run: pip install pandas")
        return

    with st.expander("📖 Required CSV format", expanded=False):
        st.markdown("**Required columns:** `" + "`, `".join(REQUIRED_COLS) + "`")
        table = "\n".join([f"| `{k}` | {FEATURE_DESCRIPTIONS[k][0]} | {FEATURE_DESCRIPTIONS[k][1]} |"
                           for k in NUMERIC_FEATURES])
        st.markdown(f"""
| Column | Name | Description |
|--------|------|-------------|
{table}
| `commit_message` | Commit Message | Full git commit message |
        """)

    st.markdown("---")
    dc, uc = st.columns([1, 2])
    with dc:
        st.markdown("**Step 1 — Download sample**")
        st.download_button("⬇️ Sample CSV", SAMPLE_CSV,
                           "sample_commits.csv", "text/csv",
                           use_container_width=True)
    with uc:
        st.markdown("**Step 2 — Upload your CSV**")
        uploaded = st.file_uploader("Upload", type=["csv"], label_visibility="collapsed")

    if uploaded is None:
        st.markdown("<div class='info-box'>👆 Download the sample CSV to see the required format, then upload your own.</div>",
                    unsafe_allow_html=True)
        return

    try:
        df = pd.read_csv(uploaded)
    except Exception as e:
        st.error(f"❌ Could not read CSV: {e}")
        return

    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        st.error(f"❌ Missing columns: `{', '.join(missing)}`")
        st.info(f"Your file has: `{', '.join(df.columns.tolist())}`")
        return

    st.success(f"✅ Loaded **{len(df)} commits**")
    st.dataframe(df.head(5), use_container_width=True)

    if st.button("🚀 Run Batch Prediction", use_container_width=True):
        results  = []
        progress = st.progress(0)
        status   = st.empty()

        for i, row in df.iterrows():
            status.markdown(f"⚙️ Analyzing commit **{i+1}** of **{len(df)}**…")
            features = {k: float(row[k]) for k in NUMERIC_FEATURES}
            res      = predict(features, str(row.get("commit_message", "")))
            results.append({
                "prediction":          "🐛 Buggy" if res["prediction"] else "✅ Clean",
                "bug_probability_%":   round(res["probability_buggy"] * 100, 2),
                "clean_probability_%": round(res["probability_clean"] * 100, 2),
                "confidence_%":        round(res["confidence"] * 100, 2),
                "risk_level": (
                    "🔴 High"   if res["probability_buggy"] >= 0.70 else
                    "🟡 Medium" if res["probability_buggy"] >= 0.40 else
                    "🟢 Low"
                ),
            })
            progress.progress((i + 1) / len(df))

        status.empty(); progress.empty()

        result_df = pd.concat([df.reset_index(drop=True), pd.DataFrame(results)], axis=1)
        n_buggy   = sum(1 for r in results if "Buggy" in r["prediction"])
        n_clean   = len(results) - n_buggy
        avg_bug   = sum(r["bug_probability_%"] for r in results) / len(results)

        st.markdown("---")
        st.markdown("### 📊 Summary")
        m1, m2, m3, m4 = st.columns(4)
        for col, label, val, color in [
            (m1, "Total",    str(len(results)), "#a8b2d8"),
            (m2, "🐛 Buggy", str(n_buggy),      "#e94560"),
            (m3, "✅ Clean", str(n_clean),       "#00d084"),
            (m4, "Avg Risk", f"{avg_bug:.1f}%",  "#f0a500"),
        ]:
            with col:
                st.markdown(f"""<div class='metric-card'>
                    <h3>{label}</h3>
                    <div class='value' style='color:{color};'>{val}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("### 📋 Detailed Results")
        show_cols = ["commit_message","prediction","bug_probability_%",
                     "clean_probability_%","confidence_%","risk_level"]
        st.dataframe(result_df[show_cols], use_container_width=True, height=350)

        st.download_button(
            "⬇️ Download Results CSV",
            result_df.to_csv(index=False),
            f"predictions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "text/csv", use_container_width=True,
        )

        st.markdown("### 🎯 Risk Distribution")
        high   = sum(1 for r in results if "High"   in r["risk_level"])
        medium = sum(1 for r in results if "Medium" in r["risk_level"])
        low    = sum(1 for r in results if "Low"    in r["risk_level"])
        n      = len(results)
        for label, count, color in [
            ("🔴 High Risk",   high,   "#e94560"),
            ("🟡 Medium Risk", medium, "#f0a500"),
            ("🟢 Low Risk",    low,    "#00d084"),
        ]:
            pct = count / n if n else 0
            st.markdown(f"""
            <div style='display:flex; align-items:center; gap:1rem; margin:0.5rem 0;'>
                <span style='color:#a8b2d8; width:130px; font-size:0.9rem;'>{label}</span>
                <div style='flex:1; background:#0f3460; border-radius:4px; height:22px;'>
                    <div style='background:{color}; width:{max(pct*100,1):.0f}%;
                                border-radius:4px; height:22px; display:flex;
                                align-items:center; padding-left:8px;
                                color:white; font-size:0.82rem; font-weight:700;'>{count}</div>
                </div>
                <span style='color:{color}; width:40px; font-weight:700;'>{pct*100:.0f}%</span>
            </div>""", unsafe_allow_html=True)

    st.markdown("<div class='footer'>CommitGuard — Batch Mode</div>", unsafe_allow_html=True)