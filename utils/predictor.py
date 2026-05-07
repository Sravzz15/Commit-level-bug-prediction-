"""
predictor.py
Loads the real model.pkl + scaler.pkl if present in the models/ folder.
Falls back to a calibrated heuristic if files are missing.
"""

import os
import math
import numpy as np

# ── Optional imports ───────────────────────────────────────────────────────────
try:
    import joblib
    JOBLIB_OK = True
except ImportError:
    JOBLIB_OK = False

try:
    from sentence_transformers import SentenceTransformer
    ST_OK = True
except ImportError:
    ST_OK = False

# ── Locate models/ folder (two levels up from utils/) ─────────────────────────
_HERE      = os.path.dirname(os.path.abspath(__file__))
_ROOT      = os.path.dirname(_HERE)                        # project root
_MODEL_DIR = os.path.join(_ROOT, "models")
_MODEL_PATH  = os.path.join(_MODEL_DIR, "model.pkl")      # your file is model.pkl
_SCALER_PATH = os.path.join(_MODEL_DIR, "scaler.pkl")

# ── Feature metadata ───────────────────────────────────────────────────────────
NUMERIC_FEATURES = ["la", "ld", "nf", "nd", "ns", "ent",
                    "ndev", "age", "aexp", "arexp", "asexp"]

FEATURE_DESCRIPTIONS = {
    "la":    ("Lines Added",          "Total lines of code added in this commit"),
    "ld":    ("Lines Deleted",        "Total lines of code deleted in this commit"),
    "nf":    ("Files Changed",        "Number of files modified"),
    "nd":    ("Directories Changed",  "Number of directories touched"),
    "ns":    ("Subsystems Changed",   "Number of subsystems/modules modified"),
    "ent":   ("Code Entropy",         "Shannon entropy of changes across files"),
    "ndev":  ("No. of Developers",    "Developers who previously touched these files"),
    "age":   ("Avg File Age (weeks)", "Average age of modified files in weeks"),
    "aexp":  ("Author Experience",    "Total commits by this author"),
    "arexp": ("Author Recent Exp.",   "Author experience on recently changed files"),
    "asexp": ("Author Sub-exp.",      "Author experience in touched subsystems"),
}

# ── Singleton model cache ──────────────────────────────────────────────────────
_model   = None
_scaler  = None
_st_model = None


def _load_real_model():
    """Try to load model.pkl + scaler.pkl. Returns True if successful."""
    global _model, _scaler
    if not JOBLIB_OK:
        return False
    if not os.path.exists(_MODEL_PATH) or not os.path.exists(_SCALER_PATH):
        return False
    try:
        if _model is None:
            _model  = joblib.load(_MODEL_PATH)
            _scaler = joblib.load(_SCALER_PATH)
        return True
    except Exception:
        return False


def _get_sentence_model():
    global _st_model
    if ST_OK and _st_model is None:
        try:
            _st_model = SentenceTransformer("all-MiniLM-L6-v2")
        except Exception:
            _st_model = None
    return _st_model


# ── Heuristic fallback ─────────────────────────────────────────────────────────
def _heuristic(features: dict, commit_message: str) -> dict:
    la    = features["la"];   ld    = features["ld"]
    nf    = features["nf"];   nd    = features["nd"]
    ns    = features["ns"];   ent   = features["ent"]
    ndev  = features["ndev"]; age   = features["age"]
    aexp  = features["aexp"]; arexp = features["arexp"]
    asexp = features["asexp"]; msg  = commit_message.lower()

    score = 0.0

    # Size of change
    churn = la + ld
    if churn > 500:   score += 0.30
    elif churn > 200: score += 0.15
    elif churn < 20:  score -= 0.10

    # Files / dirs
    if nf > 10:  score += 0.25
    elif nf > 5: score += 0.12
    elif nf == 1: score -= 0.08
    if nd > 5 or ns > 2: score += 0.15
    elif nd == 1 and ns == 1: score -= 0.05

    # Entropy
    if ent > 3.0:  score += 0.20
    elif ent > 1.5: score += 0.08
    elif ent < 0.5: score -= 0.05

    # Developer experience
    if ndev > 10:  score += 0.10
    if aexp < 50:  score += 0.20
    elif aexp > 500: score -= 0.15
    if arexp < 50: score += 0.10
    if asexp < 100: score += 0.08

    # File age
    if age > 200: score += 0.10
    elif age < 10: score += 0.05

    # Commit message signals
    risky = ["fix","bug","hotfix","patch","urgent","crash","error","null",
             "exception","revert","rollback","hack","workaround","temp",
             "undefined","broken","issue","problem","critical","security"]
    safe  = ["refactor","cleanup","style","docs","test","readme","comment",
             "chore","format","lint","typo","bump","ci","config","optimize"]
    score += sum(w in msg for w in risky) * 0.06
    score -= sum(w in msg for w in safe)  * 0.05

    prob = 1 / (1 + math.exp(-(score * 2.5 - 0.60)))
    prob = max(0.02, min(0.98, prob))

    importance = {
        "la":    min(la / 500, 1.0)    * 0.18,
        "ld":    min(ld / 200, 1.0)    * 0.10,
        "nf":    min(nf / 20,  1.0)    * 0.16,
        "ent":   min(ent / 5,  1.0)    * 0.14,
        "aexp":  (1 - min(aexp/1000,1))* 0.13,
        "ndev":  min(ndev/30,  1.0)    * 0.08,
        "age":   min(age/500,  1.0)    * 0.07,
        "nd":    min(nd/10,    1.0)    * 0.06,
        "arexp": (1-min(arexp/500,1))  * 0.05,
        "asexp": (1-min(asexp/1000,1)) * 0.04,
        "ns":    min(ns/3,     1.0)    * 0.03,
    }
    total = sum(importance.values()) or 1
    importance = {k: v/total for k, v in importance.items()}

    return {
        "prediction":         prob >= 0.50,
        "probability_buggy":  prob,
        "probability_clean":  1 - prob,
        "confidence":         max(prob, 1 - prob),
        "feature_importance": importance,
        "model_used":         "Heuristic (model.pkl not loaded)",
    }


# ── Public API ─────────────────────────────────────────────────────────────────
def predict(features: dict, commit_message: str) -> dict:
    """
    Returns dict with keys:
        prediction, probability_buggy, probability_clean,
        confidence, feature_importance, model_used
    """
    if _load_real_model():
        try:
            import pandas as pd

            X_num = pd.DataFrame([{k: features[k] for k in NUMERIC_FEATURES}])
            X_scaled = _scaler.transform(X_num)

            st_mdl = _get_sentence_model()
            if st_mdl is not None:
                emb = st_mdl.encode([commit_message])[0]
            else:
                emb = np.zeros(384)

            X_full = np.hstack([X_scaled, emb.reshape(1, -1)])

            prob   = float(_model.predict_proba(X_full)[0][1])
            label  = prob >= 0.50

            # Feature importance from real model (first 11 = numeric)
            try:
                fi_raw = _model.feature_importances_[:11]
                total  = fi_raw.sum() or 1
                fi = {NUMERIC_FEATURES[i]: float(fi_raw[i]/total) for i in range(11)}
            except Exception:
                fi = {k: 1/11 for k in NUMERIC_FEATURES}

            return {
                "prediction":         label,
                "probability_buggy":  prob,
                "probability_clean":  1 - prob,
                "confidence":         max(prob, 1 - prob),
                "feature_importance": fi,
                "model_used":         "✅ Real LightGBM (model.pkl)",
            }
        except Exception as e:
            pass  # fall through to heuristic

    return _heuristic(features, commit_message)