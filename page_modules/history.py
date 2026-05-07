import streamlit as st
import sys, os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from utils.predictor import FEATURE_DESCRIPTIONS


def render():
    st.markdown("""
    <div class='main-header'>
        <h1>📊 Prediction History</h1>
        <p>All predictions made in this session are saved here.</p>
    </div>
    """, unsafe_allow_html=True)

    history = st.session_state.get("prediction_history", [])

    if not history:
        st.markdown("""
        <div style='text-align:center; padding:4rem 2rem;'>
            <div style='font-size:5rem;'>📭</div>
            <h3 style='color:#6c757d; margin-top:1rem;'>No predictions yet</h3>
            <p style='color:#4a5568;'>
                Go to <b style='color:#e94560;'>🔮 Predict Commit</b>
                in the sidebar and analyze your first commit.
            </p>
        </div>
        """, unsafe_allow_html=True)
        return

    n       = len(history)
    n_buggy = sum(1 for h in history if "Buggy" in h["prediction"])
    n_clean = n - n_buggy

    m1, m2, m3 = st.columns(3)
    with m1:
        st.markdown(f"""<div class='metric-card'>
            <h3>Total Analyzed</h3>
            <div class='value' style='color:#a8b2d8;'>{n}</div>
        </div>""", unsafe_allow_html=True)
    with m2:
        st.markdown(f"""<div class='metric-card'>
            <h3>🐛 Buggy</h3>
            <div class='value' style='color:#e94560;'>{n_buggy}</div>
            <div class='sub'>{n_buggy/n*100:.1f}%</div>
        </div>""", unsafe_allow_html=True)
    with m3:
        st.markdown(f"""<div class='metric-card'>
            <h3>✅ Clean</h3>
            <div class='value' style='color:#00d084;'>{n_clean}</div>
            <div class='sub'>{n_clean/n*100:.1f}%</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")

    fc1, fc2 = st.columns([2, 1])
    with fc1:
        search = st.text_input("🔎 Search", placeholder="Filter by commit message…",
                               label_visibility="collapsed")
    with fc2:
        filt = st.selectbox("Filter", ["All", "🐛 Buggy only", "✅ Clean only"],
                            label_visibility="collapsed")

    items = list(reversed(history))
    if search:
        items = [h for h in items if search.lower() in h["commit_message"].lower()]
    if filt == "🐛 Buggy only":
        items = [h for h in items if "Buggy" in h["prediction"]]
    elif filt == "✅ Clean only":
        items = [h for h in items if "Clean" in h["prediction"]]

    st.markdown(f"<p style='color:#4a5568; font-size:0.85rem;'>Showing <b>{len(items)}</b> of <b>{n}</b> (newest first)</p>",
                unsafe_allow_html=True)

    for item in items:
        is_buggy = "Buggy" in item["prediction"]
        bcolor   = "#e94560" if is_buggy else "#00d084"
        icon     = "🐛" if is_buggy else "✅"

        with st.expander(f"{icon}  {item['commit_message']}  |  {item['probability']} bug risk  |  {item['timestamp']}"):
            ea, eb = st.columns(2)
            with ea:
                st.markdown(f"""
                <div style='background:#16213e; border:2px solid {bcolor};
                            border-radius:10px; padding:1.2rem; text-align:center;'>
                    <div style='font-size:3rem;'>{icon}</div>
                    <div style='color:{bcolor}; font-size:1.5rem; font-weight:800;'>{item["prediction"]}</div>
                    <div style='color:#a8b2d8; margin-top:0.4rem;'>
                        Bug Risk: <b style='color:{bcolor}; font-size:1.1rem;'>{item["probability"]}</b>
                    </div>
                    <div style='color:#4a5568; font-size:0.8rem; margin-top:0.4rem;'>
                        🕐 {item["timestamp"]}
                    </div>
                </div>""", unsafe_allow_html=True)
            with eb:
                st.markdown("**📊 Metrics used:**")
                for k, v in item.get("features", {}).items():
                    label = FEATURE_DESCRIPTIONS.get(k, (k, ""))[0]
                    st.markdown(f"""
                    <div style='display:flex; justify-content:space-between;
                                border-bottom:1px solid #1a1a2e; padding:0.2rem 0; font-size:0.85rem;'>
                        <span style='color:#a8b2d8;'>{label} <span style='color:#4a5568;'>({k})</span></span>
                        <span style='color:#e94560; font-weight:700;'>{v}</span>
                    </div>""", unsafe_allow_html=True)

    st.markdown("---")
    if st.button("🗑️ Clear History", key="clear_hist"):
        st.session_state["prediction_history"] = []
        st.rerun()

    st.markdown("<div class='footer'>CommitGuard — Session History</div>", unsafe_allow_html=True)