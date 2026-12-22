# SalesVision Pro – Installation Guide

## Prerequisites
- **Python 3.10 or newer** (verified on Python `3.12.10`, Windows PowerShell)
- **Git** (optional, for cloning)
- Internet access to install Python packages and download the dataset (tests run fully offline)

---

## 1. Local Setup (Windows PowerShell)

```powershell
# 1. Navigate to the project folder
cd SalesVision_Pro

# 2. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
python -m pip install -r requirements.txt
```

### macOS / Linux

```bash
cd SalesVision_Pro
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

---

## 2. Obtain the Dataset

Because `Sample_Superstore.csv` is Tableau proprietary sample data, it is **excluded from Git**. Download it manually into `data/raw/Sample_Superstore.csv`:

- **Direct URL:** `https://huggingface.co/s-a-n-08/superstoredataset1/resolve/main/Sample%20-%20Superstore.csv`
- **Alternative Mirror:** [Kaggle – Superstore Dataset](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final)
- **Expected SHA-256:** `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`

---

## 3. Verify Installation

```bash
python -m compileall main.py src tests
python main.py
python -m pytest -v
```

---

## 4. Google Colab Setup

1. Upload `notebooks/SalesVision_Analysis.ipynb` to [Google Colab](https://colab.research.google.com/).
2. Upload the `src/` folder and place `Sample_Superstore.csv` under `data/raw/Sample_Superstore.csv` (or mount Google Drive and update `PROJECT_ROOT` in Cell 1).
3. Run cells `1` through `12` sequentially (`pandas`, `numpy`, `scikit-learn`, `matplotlib`, and `seaborn` are pre-installed in Colab).
