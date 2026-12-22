# SalesVision Pro – GitHub Release Checklist (Phase 17)

**Status:** **Ready locally — NOT pushed / NO remote created** (awaiting explicit user approval).

---

## Pre-Release Verification Checklist

- [x] `README.md` complete with overview, architecture, install/run steps, status, and dataset source instructions.
- [x] `.gitignore` excludes `data/raw/*.csv`, `data/processed/*.csv`, `outputs/cleaned_data/*.csv`, `__pycache__/`, `.pytest_cache/`, `.venv/`, `.env`, IDE/OS files, and temp files.
- [x] `requirements.txt` declares all core runtime and test packages (`pandas`, `numpy`, `scikit-learn`, `matplotlib`, `seaborn`, `pytest`).
- [x] Zero restricted dataset CSV files staged or tracked (`git check-ignore -v` verified).
- [x] Zero secrets, API keys, tokens, or passwords detected (regex scan: `0` hits).
- [x] Zero personal local Windows paths detected (`0` hits across source, docs, and reports).
- [x] Zero unnecessary `.tmp`, `.bak`, `.log`, or `.swp` files present.
- [x] Zero broken relative Markdown links across repository documentation.
- [x] All `src/*.py` modules (12) and `tests/test_*.py` files (13) compile cleanly (`python -m compileall main.py src tests`).
- [x] Complete `pytest` suite passes without weakening any tests.
- [x] `notebooks/SalesVision_Analysis.ipynb` is valid `nbformat 4.5` with `12/12` executed code cells and `0` placeholder cells.
- [x] All `35/35` PNG charts pass Pillow `Image.verify()` (`3.20 MiB` total — GitHub friendly).
- [ ] **Pending user approval:** Rename branch to `main`, create initial local commit (`git commit`), add GitHub remote (`SalesVision-Pro`), and push (`git push -u origin main`).

---

## Manual Publishing Steps (Run ONLY After Approval)

```powershell
# 1. Review exact files to be committed (run git add . first if new docs were added)
git status

# 2. Rename initial branch to main and commit locally
git branch -M main
git commit -m "Complete SalesVision Pro analytics, BI, forecasting, dashboards, tests, and docs"

# 3. Create GitHub repo named SalesVision-Pro (without README/gitignore), then connect & push:
git remote add origin https://github.com/<your-username>/SalesVision-Pro.git
git push -u origin main
```

---

## Dataset Notice for Public Visitors
`Sample_Superstore.csv` is **not** committed due to Tableau's proprietary sample-data licensing. Visitors should follow [INSTALLATION_GUIDE.md](07_INSTALLATION_GUIDE.md) and [data/DATASET_INFO.md](../data/DATASET_INFO.md) to download the file locally before running `python main.py`.
