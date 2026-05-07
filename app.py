import streamlit as st
import sys
import os
import importlib

# ── Make sure Python can find page_modules and utils from any working directory
_BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _BASE)
sys.path.insert(0, os.path.join(_BASE, "page_modules"))
sys.path.insert(0, os.path.join(_BASE, "utils"))

st.set_page_config(
    page_title="CommitGuard - Bug Predictor",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
#MainMenu {visibility: hidden;}
footer    {visibility: hidden;}
header    {visibility: hidden;}

.main-header {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    padding: 2rem;
    border-radius: 12px;
    text-align: center;
    margin-bottom: 2rem;
    box-shadow: 0 4px 20px rgba(0,0,0,0.3);
}
.main-header h1 { color:#e94560; font-size:2.8rem; font-weight:800; letter-spacing:2px; margin:0; }
.main-header p  { color:#a8b2d8; font-size:1.1rem; margin-top:0.5rem; }

.metric-card {
    background: linear-gradient(135deg,#1a1a2e,#16213e);
    border: 1px solid #0f3460;
    border-radius: 10px;
    padding: 1.2rem;
    text-align: center;
    margin-bottom: 0.5rem;
}
.metric-card h3    { color:#a8b2d8; font-size:0.85rem; margin:0; text-transform:uppercase; letter-spacing:1px; }
.metric-card .value{ color:#e94560; font-size:2rem; font-weight:bold; margin:0.4rem 0; }
.metric-card .sub  { color:#6c757d; font-size:0.8rem; }

.result-buggy {
    background: linear-gradient(135deg,#2d1b1b,#3d1515);
    border: 2px solid #e94560;
    border-radius: 12px;
    padding: 2rem;
    text-align: center;
    box-shadow: 0 0 20px rgba(233,69,96,0.5);
}
.result-clean {
    background: linear-gradient(135deg,#1b2d1b,#153d15);
    border: 2px solid #00d084;
    border-radius: 12px;
    padding: 2rem;
    text-align: center;
    box-shadow: 0 0 20px rgba(0,208,132,0.5);
}
.result-emoji { font-size:4rem; margin-bottom:0.5rem; }
.result-title { font-size:2rem; font-weight:800; margin:0; }
.result-buggy .result-title { color:#e94560; }
.result-clean .result-title { color:#00d084; }

.section-header {
    color:#e94560; font-size:1.2rem; font-weight:700;
    border-bottom:2px solid #0f3460;
    padding-bottom:0.5rem; margin-bottom:1rem; margin-top:1rem;
}
.info-box {
    background:#0f3460; border-left:4px solid #e94560;
    border-radius:0 8px 8px 0; padding:0.8rem 1rem;
    margin:0.5rem 0; font-size:0.85rem; color:#a8b2d8;
}
.risk-tip {
    border-left:4px solid; border-radius:0 8px 8px 0;
    padding:0.8rem 1rem; margin:0.4rem 0; background:#16213e;
}
.footer {
    text-align:center; color:#4a5568; font-size:0.8rem;
    margin-top:3rem; padding:1rem; border-top:1px solid #1a1a2e;
}
</style>
""", unsafe_allow_html=True)

# ── Load page modules by their EXACT file names ────────────────────────────────
predict_page = importlib.import_module("predict")
batch_page   = importlib.import_module("batch")
history_page = importlib.import_module("history")

# about.py may or may not exist — load safely
try:
    about_page = importlib.import_module("about")
    HAS_ABOUT = True
except Exception:
    HAS_ABOUT = False

# ── Session state ──────────────────────────────────────────────────────────────
if "current_page" not in st.session_state:
    st.session_state["current_page"] = "predict"
if "prediction_history" not in st.session_state:
    st.session_state["prediction_history"] = []

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center; padding:1.5rem 0 1rem 0;'>
        <span style='font-size:3.5rem;'>🛡️</span>
        <h2 style='color:#e94560; margin:0.3rem 0 0 0; font-size:1.5rem; font-weight:800;'>CommitGuard</h2>
        <p style='color:#a8b2d8; font-size:0.8rem; margin:0;'>Bug Prediction System</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("<p style='color:#4a5568; font-size:0.75rem; text-transform:uppercase; "
                "letter-spacing:1px; margin-bottom:0.5rem;'>Navigation</p>",
                unsafe_allow_html=True)

    nav_items = [
        ("predict", "🔮 Predict Commit"),
        ("batch",   "📂 Batch Predict"),
        ("history", "📊 History"),
        ("about",   "ℹ️  About"),
    ]

    for key, label in nav_items:
        if st.session_state["current_page"] == key:
            st.markdown(f"""
            <div style='background:#0f3460; border:1px solid #e94560; border-radius:8px;
                        padding:0.6rem 1rem; margin:2px 0; color:#e94560;
                        font-size:0.95rem; font-weight:600;'>{label}</div>
            """, unsafe_allow_html=True)
        else:
            if st.button(label, key=f"nav_{key}", use_container_width=True):
                st.session_state["current_page"] = key
                st.rerun()

    st.markdown("---")
    st.markdown("""
    <div class='info-box'>
        <b>📈 Model Performance</b><br>
        Accuracy: <b style='color:#00d084'>95.5%</b><br>
        ROC-AUC:  <b style='color:#00d084'>96.7%</b><br>
        Model: <b>LightGBM</b>
    </div>
    """, unsafe_allow_html=True)

    n_hist = len(st.session_state.get("prediction_history", []))
    st.markdown(f"""
    <div style='margin-top:1rem; text-align:center;'>
        <p style='color:#4a5568; font-size:0.75rem;'>
            Trained on 20,000 commits<br>
            Session predictions: <b style='color:#a8b2d8;'>{n_hist}</b>
        </p>
    </div>
    """, unsafe_allow_html=True)

# ── Route ──────────────────────────────────────────────────────────────────────
page = st.session_state["current_page"]

if page == "predict":
    predict_page.render()
elif page == "batch":
    batch_page.render()
elif page == "history":
    history_page.render()
elif page == "about":
    if HAS_ABOUT:
        about_page.render()
    else:
        st.markdown("""
        <div class='main-header'>
            <h1>ℹ️ About CommitGuard</h1>
            <p>AI-powered commit bug prediction system</p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("""
        ## 🎯 What is CommitGuard?
        CommitGuard predicts whether a software commit will introduce a bug using:
        - **11 code metrics** from git diff/log
        - **BERT embeddings** of the commit message
        - **LightGBM classifier** trained on 20,000 commits

        ## 📈 Model Performance
        | Model | Accuracy | ROC-AUC |
        |-------|----------|---------|
        | Logistic Regression | 95.3% | 96.4% |
        | XGBoost | 95.4% | 96.9% |
        | **LightGBM** | **95.5%** | **96.7%** |

        ## 🚀 Run
        ```bash
        streamlit run app.py
        ```
        """)