# 🛡️ CommitGuard — Commit Bug Predictor

> Predict whether a software commit will introduce a bug — before you push.

## 📊 Model Performance
| Model | Accuracy | ROC-AUC |
|-------|----------|---------|
| Logistic Regression | 95.3% | 96.4% |
| XGBoost | 95.4% | 96.9% |
| **LightGBM (used)** | **95.5%** | **96.7%** |

Trained on **20,000 commits** with BERT (all-MiniLM-L6-v2) embeddings + 11 code metrics.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the app
```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`

---

## 🔌 Connect Your Trained Model (Optional)

The app works out-of-the-box with a calibrated heuristic.
To use your real trained model from the Colab notebook:

**In Colab, add at the end of your notebook:**
```python
import joblib
joblib.dump(lgb, 'lgb_model.pkl')
joblib.dump(scaler, 'scaler.pkl')
```

**Then download and place in the `models/` folder:**
```
commit_bug_predictor/
└── models/
    ├── lgb_model.pkl
    └── scaler.pkl
```

Restart Streamlit — it will automatically detect and use the real model.

---

## 📁 Project Structure
```
commit_bug_predictor/
├── app.py                   ← Main Streamlit entry point
├── requirements.txt
├── README.md
├── models/
│   ├── lgb_model.pkl        ← (your trained model goes here)
│   └── scaler.pkl           ← (your fitted scaler goes here)
├── pages/
│   ├── predict.py           ← Single commit prediction
│   ├── batch.py             ← CSV batch prediction
│   ├── history.py           ← Prediction history
│   └── about.py             ← Documentation
└── utils/
    └── predictor.py         ← Core ML logic
```

---

## 📊 Features Used

| Feature | Description |
|---------|-------------|
| `la` | Lines added |
| `ld` | Lines deleted |
| `nf` | Number of files changed |
| `nd` | Number of directories changed |
| `ns` | Number of subsystems changed |
| `ent` | Code entropy (change scatter) |
| `ndev` | Number of developers on touched files |
| `age` | Average age of modified files (weeks) |
| `aexp` | Author's total experience (commits) |
| `arexp` | Author's recent file experience |
| `asexp` | Author's subsystem experience |
| `commit_message` | BERT-encoded commit message text |