import streamlit as st
import sys, os

# Ensure project root is on path so 'utils' is importable
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from utils.predictor import predict, NUMERIC_FEATURES, FEATURE_DESCRIPTIONS
from datetime import datetime

TEMPLATES = {
    "Small Fix": {
        "la": 15, "ld": 5, "nf": 1, "nd": 1, "ns": 1,
        "ent": 0.30, "ndev": 2, "age": 30.0, "aexp": 400,
        "arexp": 200.0, "asexp": 350.0,
        "msg": "fix: correct off-by-one error in loop counter",
    },
    "Large Feature": {
        "la": 850, "ld": 200, "nf": 18, "nd": 6, "ns": 3,
        "ent": 4.20, "ndev": 12, "age": 95.0, "aexp": 120,
        "arexp": 80.0, "asexp": 140.0,
        "msg": "feat: add new payment gateway integration with retry logic",
    },
    "Hotfix": {
        "la": 40, "ld": 10, "nf": 3, "nd": 2, "ns": 2,
        "ent": 1.10, "ndev": 5, "age": 200.0, "aexp": 50,
        "arexp": 30.0, "asexp": 60.0,
        "msg": "hotfix: patch critical null pointer exception in auth handler",
    },
}


def render():
    st.markdown("""
    <div class='main-header'>
        <h1>🔮 Predict Commit Risk</h1>
        <p>Enter your commit details below to find out if it's likely to introduce a bug.</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Template quick-fill ──────────────────────────────────────────────────
    st.markdown("### ⚡ Quick-fill with a template")
    c1, c2, c3 = st.columns(3)
    chosen = None
    with c1:
        if st.button("🔧 Small Fix",     key="tpl_s", use_container_width=True): chosen = "Small Fix"
    with c2:
        if st.button("🚀 Large Feature", key="tpl_l", use_container_width=True): chosen = "Large Feature"
    with c3:
        if st.button("🚨 Hotfix",        key="tpl_h", use_container_width=True): chosen = "Hotfix"

    if chosen:
        st.session_state["tpl"] = TEMPLATES[chosen]
        st.rerun()

    tpl = st.session_state.get("tpl", {})
    st.markdown("---")

    # ── Input form ───────────────────────────────────────────────────────────
    with st.form("predict_form"):

        st.markdown("<div class='section-header'>💬 Commit Message</div>", unsafe_allow_html=True)
        commit_message = st.text_area(
            "msg", label_visibility="collapsed",
            value=tpl.get("msg", ""),
            height=110,
            placeholder="e.g. fix: resolve null pointer exception in user service",
        )

        st.markdown("---")
        st.markdown("<div class='section-header'>📊 Code Metrics</div>", unsafe_allow_html=True)
        st.markdown("<div class='info-box'>💡 Get these values from <b>git diff --stat</b> and <b>git log</b>. Hover each <b>?</b> for details.</div>",
                    unsafe_allow_html=True)

        r1a, r1b, r1c = st.columns(3)
        with r1a:
            la = st.number_input("🟢 Lines Added (la)",   0, 50000, int(tpl.get("la",   50)),  help=FEATURE_DESCRIPTIONS["la"][1])
        with r1b:
            ld = st.number_input("🔴 Lines Deleted (ld)", 0, 20000, int(tpl.get("ld",   20)),  help=FEATURE_DESCRIPTIONS["ld"][1])
        with r1c:
            nf = st.number_input("📁 Files Changed (nf)", 0, 200,   int(tpl.get("nf",    3)),  help=FEATURE_DESCRIPTIONS["nf"][1])

        r2a, r2b, r2c = st.columns(3)
        with r2a:
            nd  = st.number_input("📂 Directories (nd)",   1, 50,  int(tpl.get("nd",    2)),   help=FEATURE_DESCRIPTIONS["nd"][1])
        with r2b:
            ns  = st.number_input("🧩 Subsystems (ns)",    1, 5,   int(tpl.get("ns",    1)),   help=FEATURE_DESCRIPTIONS["ns"][1])
        with r2c:
            ent = st.number_input("🌀 Entropy (ent)",      0.0, 15.0, float(tpl.get("ent", 0.9)),
                                  step=0.1, format="%.2f", help=FEATURE_DESCRIPTIONS["ent"][1])

        st.markdown("<div class='section-header'>👤 Developer History</div>", unsafe_allow_html=True)

        r3a, r3b, r3c = st.columns(3)
        with r3a:
            ndev = st.number_input("👥 No. Developers (ndev)", 0, 100, int(tpl.get("ndev", 3)),  help=FEATURE_DESCRIPTIONS["ndev"][1])
        with r3b:
            age  = st.number_input("⏳ File Age weeks (age)",  0.0, 3000.0, float(tpl.get("age", 18.0)),
                                   step=1.0, format="%.1f", help=FEATURE_DESCRIPTIONS["age"][1])
        with r3c:
            aexp = st.number_input("🏆 Author Exp. (aexp)",   0, 5000, int(tpl.get("aexp", 284)), help=FEATURE_DESCRIPTIONS["aexp"][1])

        r4a, r4b, _ = st.columns(3)
        with r4a:
            arexp = st.number_input("📈 Recent Exp. (arexp)", 0.0, 1000.0, float(tpl.get("arexp", 191.0)),
                                    step=1.0, format="%.1f", help=FEATURE_DESCRIPTIONS["arexp"][1])
        with r4b:
            asexp = st.number_input("🔬 Sub-exp. (asexp)",   0.0, 3000.0, float(tpl.get("asexp", 229.0)),
                                    step=1.0, format="%.1f", help=FEATURE_DESCRIPTIONS["asexp"][1])

        st.markdown("")
        submitted = st.form_submit_button("🔍  Analyze Commit Risk", use_container_width=True)

    # ── Results ──────────────────────────────────────────────────────────────
    if submitted:
        if not commit_message.strip():
            st.warning("⚠️ Please enter a commit message.")
            return

        features = dict(la=la, ld=ld, nf=nf, nd=nd, ns=ns,
                        ent=ent, ndev=ndev, age=age,
                        aexp=aexp, arexp=arexp, asexp=asexp)

        with st.spinner("🔄 Analyzing commit…"):
            result = predict(features, commit_message)

        is_buggy   = result["prediction"]
        prob_buggy = result["probability_buggy"]
        prob_clean = result["probability_clean"]
        confidence = result["confidence"]

        st.markdown("---")
        st.markdown("## 📋 Prediction Result")

        vc, pc = st.columns(2)
        with vc:
            if is_buggy:
                st.markdown("""
                <div class='result-buggy'>
                    <div class='result-emoji'>🐛</div>
                    <div class='result-title'>BUGGY COMMIT</div>
                    <p style='color:#e94560; margin:0.5rem 0;'>High risk of introducing a bug</p>
                    <p style='color:#a8b2d8; font-size:0.9rem;'>Review carefully before pushing</p>
                </div>""", unsafe_allow_html=True)
            else:
                st.markdown("""
                <div class='result-clean'>
                    <div class='result-emoji'>✅</div>
                    <div class='result-title'>CLEAN COMMIT</div>
                    <p style='color:#00d084; margin:0.5rem 0;'>Low risk — looks safe!</p>
                    <p style='color:#a8b2d8; font-size:0.9rem;'>Proceed with confidence</p>
                </div>""", unsafe_allow_html=True)

        with pc:
            bc = "#e94560" if is_buggy else "#00d084"
            st.markdown(f"""
            <div class='metric-card'>
                <h3>🐛 Bug Probability</h3>
                <div class='value' style='color:{bc};'>{prob_buggy*100:.1f}%</div>
                <div class='sub'>chance of introducing a bug</div>
            </div>
            <div class='metric-card'>
                <h3>✅ Clean Probability</h3>
                <div class='value' style='color:#00d084;'>{prob_clean*100:.1f}%</div>
            </div>
            <div class='metric-card'>
                <h3>🎯 Confidence</h3>
                <div class='value' style='color:#f0a500;'>{confidence*100:.1f}%</div>
                <div class='sub'>{result["model_used"]}</div>
            </div>""", unsafe_allow_html=True)

        # Progress bars
        st.markdown("<br>", unsafe_allow_html=True)
        pb1, pb2 = st.columns(2)
        with pb1:
            st.markdown("**🐛 Buggy Probability**")
            st.progress(prob_buggy)
            st.caption(f"{prob_buggy*100:.2f}%")
        with pb2:
            st.markdown("**✅ Clean Probability**")
            st.progress(prob_clean)
            st.caption(f"{prob_clean*100:.2f}%")

        # Feature importance
        st.markdown("---")
        st.markdown("### 🔑 Feature Importance — What drove this prediction?")
        fi = result["feature_importance"]
        sorted_fi = sorted(fi.items(), key=lambda x: x[1], reverse=True)
        max_val = max(v for _, v in sorted_fi) or 1

        fi_c1, fi_c2 = st.columns(2)
        for idx, (feat, val) in enumerate(sorted_fi):
            pct   = int(val / max_val * 100)
            fname = FEATURE_DESCRIPTIONS.get(feat, (feat, ""))[0]
            fval  = features.get(feat, "?")
            col   = fi_c1 if idx % 2 == 0 else fi_c2
            with col:
                st.markdown(f"""
                <div style='margin:0.5rem 0;'>
                  <div style='display:flex; justify-content:space-between; margin-bottom:3px;'>
                    <span style='color:#a8b2d8; font-size:0.85rem;'>
                      {fname} <span style='color:#4a5568;'>({feat}={fval})</span>
                    </span>
                    <span style='color:#e94560; font-size:0.85rem; font-weight:700;'>{val*100:.1f}%</span>
                  </div>
                  <div style='background:#0f3460; border-radius:4px; height:10px;'>
                    <div style='background:linear-gradient(90deg,#e94560,#c2185b);
                                width:{pct}%; border-radius:4px; height:10px;'></div>
                  </div>
                </div>""", unsafe_allow_html=True)

        # Risk tips
        st.markdown("---")
        st.markdown("### 💡 Risk Analysis & Recommendations")
        tips = []
        churn = la + ld
        if churn > 500:
            tips.append(("#e94560", "🔴 High — Large change size",
                         f"{churn} total lines modified. Split into smaller commits."))
        elif churn > 100:
            tips.append(("#f0a500", "🟡 Medium — Moderate change size",
                         f"{churn} lines changed. Review carefully."))
        if nf > 10:
            tips.append(("#e94560", "🔴 High — Many files changed",
                         f"{nf} files modified — harder to review."))
        if ent > 3.0:
            tips.append(("#e94560", "🔴 High — High code entropy",
                         f"Entropy {ent:.2f}: changes scattered across many files."))
        elif ent > 1.5:
            tips.append(("#f0a500", "🟡 Medium — Moderate entropy",
                         f"Moderate scatter (entropy={ent:.2f})."))
        if aexp < 100:
            tips.append(("#f0a500", "🟡 Medium — Low author experience",
                         f"Only {aexp} prior commits — peer review recommended."))
        if any(w in commit_message.lower() for w in ["fix","hotfix","patch","bug","null","crash"]):
            tips.append(("#f0a500", "🟡 Medium — Bug-fix type commit",
                         "Bug-fix commits have higher re-introduction risk historically."))
        if not tips:
            tips.append(("#00d084", "🟢 Low — All metrics look good",
                         "No major risk factors detected. Safe to push."))

        for color, title, desc in tips:
            st.markdown(f"""
            <div class='risk-tip' style='border-color:{color};'>
                <b style='color:{color};'>{title}</b><br>
                <span style='color:#a8b2d8; font-size:0.9rem;'>{desc}</span>
            </div>""", unsafe_allow_html=True)

        # Save to history
        st.session_state["prediction_history"].append({
            "timestamp":      datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "commit_message": commit_message[:60] + ("…" if len(commit_message) > 60 else ""),
            "prediction":     "🐛 Buggy" if is_buggy else "✅ Clean",
            "probability":    f"{prob_buggy*100:.1f}%",
            "features":       features,
        })
        st.success("✅ Saved to History tab.")

    st.markdown("<div class='footer'>CommitGuard — LightGBM + BERT | 20,000 commits | 95.5% accuracy</div>",
                unsafe_allow_html=True)