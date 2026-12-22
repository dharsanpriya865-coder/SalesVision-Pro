# SalesVision Pro

**Intelligent Retail Sales Analytics and Business Insights Platform**

Developed as part of the **Codomax AI & ML Internship – Module 02: Sales Data Analysis Using Python**.

---

## Project Overview

SalesVision Pro is a modular Python data analytics project designed to transform raw retail sales CSV datasets into structured, actionable business intelligence. It is built for seamless execution in both **Google Colab** and local **Python 3** environments.

### Project Status

- **Completed Phases:** Phases 1–16 & 18 (Architecture, Dataset, Analytics, Business Insights, Dashboards, Forecasting, Streamlit Web App, Testing `143 passed`, Final Docs, Portfolio, Submission Package)
- **GitHub Readiness (Phase 17):** Local Git initialized, restricted CSVs excluded, checklist complete — **awaiting explicit user approval before commit / remote / push**
- **Authoritative Progress Tracker:** See [PHASE_PROGRESS.md](PHASE_PROGRESS.md) | **Completion Report:** [FINAL_PROJECT_COMPLETION_REPORT.md](FINAL_PROJECT_COMPLETION_REPORT.md)

---

## Objectives

The platform is designed to answer key retail business questions:

1. Which products and categories generate the highest and lowest revenue?
2. Which cities drive the most sales and orders?
3. Which months perform best and how do sales trend over time?
4. What are the customer purchasing patterns (unique, repeat, frequency, contribution)?
5. Where are potential sales opportunities being missed?

---

## Technology Stack

| Technology | Purpose |
| :--- | :--- |
| Python 3 | Core programming language |
| Pandas | Data loading, cleaning, and manipulation |
| NumPy | Numerical analysis |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| Scikit-learn | Leakage-free preprocessing pipelines (`ColumnTransformer`, `SimpleImputer`, `StandardScaler`, `OneHotEncoder`) |
| Pytest | Automated unit and integration testing |
| Google Colab | Cloud notebook development and execution |
| CSV | Input dataset and exported report format |
| Git & GitHub | Version control and final submission |

---

## Dataset Details

The project uses the **Sample – Superstore** US retail sales dataset (saved unmodified in `data/raw/Sample_Superstore.csv`). Full metadata, selection rationale, data dictionary, and read-only validation findings are documented in [data/DATASET_INFO.md](data/DATASET_INFO.md).

| Attribute | Value |
| :--- | :--- |
| **Dataset Name** | Sample – Superstore (US Retail Sales Dataset) |
| **File Path** | `data/raw/Sample_Superstore.csv` |
| **Source URL** | `https://huggingface.co/s-a-n-08/superstoredataset1/resolve/main/Sample%20-%20Superstore.csv` |
| **Origin / License** | Tableau Software sample benchmark data (free for educational & non-commercial portfolio use; no formal OSS license) |
| **Dimensions** | `9,994` rows × `21` columns |
| **Order Date Range** | `2014-01-03` to `2017-12-30` (4 calendar years) |
| **Encoding** | `cp1252` (load with `pd.read_csv(..., encoding="cp1252")`) |
| **Missing Values** | `0` across all columns |
| **Key Quality Notes** | `1` exact duplicate transaction (excl. `Row ID`), `8` duplicate `(Order ID, Product ID)` pairs, `16` `Product Name` values with trailing whitespace, `449` ZIP codes missing leading zeros as integers |
| **SHA-256** | `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` |

> The original file in `data/raw/` is kept strictly unchanged locally and is **excluded from Git via `.gitignore`** so restricted Tableau sample CSVs are never redistributed publicly. To reproduce locally, download from the source URL above into `data/raw/Sample_Superstore.csv`. Cleaned and derived datasets are written locally to `data/processed/`.

---

## Project Architecture

```text
SalesVision_Pro/
│
├── .streamlit/
│   └── config.toml              # Streamlit theme, headless server, XSRF & telemetry config
│
├── data/
│   ├── DATASET_INFO.md          # Dataset source, license, data dictionary & quality report
│   ├── raw/
│   │   └── Sample_Superstore.csv       # Original unmodified retail sales dataset (9,994 x 21)
│   ├── processed/
│   │   ├── superstore_cleaned.csv      # Cleaned & validated dataset (9,993 x 21, UTF-8)
│   │   └── superstore_preprocessed.csv # Feature-engineered dataset (9,993 x 28, UTF-8)
│   └── external/                # Supplementary external datasets
│
├── notebooks/
│   └── SalesVision_Analysis.ipynb  # Google Colab & Jupyter analysis notebook
│
├── src/
│   ├── __init__.py
│   ├── analysis_utils.py        # Shared loading, validation, safe KPI & plotting helpers
│   ├── data_loader.py           # Dataset importing and integration
│   ├── data_cleaning.py         # Missing values, duplicates, types, invalid records
│   ├── data_preprocessing.py    # Feature engineering and Scikit-learn ML pipelines
│   ├── exploratory_analysis.py  # Phase 6 EDA, distributions, correlations & outliers
│   ├── sales_analysis.py        # Phase 7 KPIs, time trends, regions, segments & discounts
│   ├── product_analysis.py      # Phase 8 category/SKU performance & ambiguity report
│   ├── customer_analysis.py     # Phase 9 customer LTV, frequency & descriptive RFM
│   ├── city_analysis.py         # Phase 10 (City, State) analysis & collision report
│   ├── visualization.py         # Phase 12 consolidated dashboards & Pillow PNG catalog
│   ├── forecasting.py           # Phase 13 chronological monthly sales forecasting (MAE/RMSE)
│   ├── business_insights.py     # Phase 11 executive KPIs, risks & recommendations
│   ├── app_helpers.py           # Streamlit CSV validation, filtering, KPIs & demo-data fallback
│   └── ui_components.py         # Reusable BI design system, cards, SVG icons & Plotly theme
│
├── outputs/
│   ├── charts/                  # 35 Pillow-verified PNG charts across 8 folders
│   ├── reports/                 # Full CSV/TXT/MD reports incl. forecasting & visualization catalog
│   └── cleaned_data/            # Optional export staging folder (gitignored CSVs)
│
├── tests/
│   ├── test_data_loader.py      # Phase 3 tests (18 tests)
│   ├── test_data_cleaning.py    # Phase 4 tests (15 tests)
│   ├── test_data_preprocessing.py # Phase 5 tests (9 tests)
│   ├── test_exploratory_analysis.py # Phase 6 tests (8 tests)
│   ├── test_sales_analysis.py   # Phase 7 tests (6 tests)
│   ├── test_product_analysis.py # Phase 8 tests (5 tests)
│   ├── test_customer_analysis.py # Phase 9 tests (6 tests)
│   ├── test_city_analysis.py    # Phase 10 tests (4 tests)
│   ├── test_business_insights.py # Phase 11 tests (5 tests)
│   ├── test_visualization.py    # Phase 12 tests (2 tests)
│   ├── test_forecasting.py      # Phase 13 tests (4 tests)
│   ├── test_pipeline.py         # Phase 15 end-to-end regression test (1 test)
│   ├── test_edge_cases.py       # Edge-case & robustness tests (19 tests)
│   ├── test_qa_deliverables.py  # QA, links & privacy deliverable checks (4 tests)
│   ├── test_streamlit_app.py    # Streamlit helpers & 7-page AppTest checks (16 tests)
│   ├── test_streamlit_cloud_ready.py # Cloud Demo Mode fallback tests (9 tests)
│   └── test_ui_components.py    # UI design system & YoY delta tests (12 tests)
│
├── PHASE_PROGRESS.md            # Detailed phase-by-phase tracking log
├── DEPLOYMENT_GUIDE.md          # Streamlit Community Cloud deployment guide
├── app.py                       # Interactive 7-page Streamlit + Plotly web dashboard
├── main.py                      # Pipeline entry point
├── requirements.txt             # Python package dependencies
├── README.md                    # Project documentation
└── .gitignore                   # Git exclusion rules
```

---

## Execution Instructions

### Option 1: Local Python Environment

1. **Clone the repository and navigate to the project directory:**
   ```bash
   git clone https://github.com/dharsanpriya865-coder/SalesVision-Pro
   cd SalesVision-Pro
   ```

2. **Create and activate a virtual environment (recommended):**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the complete CLI pipeline (Phases 3–13):**
   ```bash
   python main.py
   ```

5. **Launch the interactive Streamlit + Plotly web dashboard:**
   ```bash
   streamlit run app.py
   ```

6. **Compile-check and run automated tests:**
   ```bash
   python -m compileall app.py main.py src tests
   python -m pytest -v
   ```

### Option 2: Google Colab

1. Upload `notebooks/SalesVision_Analysis.ipynb` to [Google Colab](https://colab.research.google.com/) (or open it directly from GitHub).
2. Upload the required dataset(s) into `data/raw/` (or mount Google Drive).
3. Run the notebook cells sequentially from top to bottom.

---

## Planned Deliverables

- Modular Python analytics source code (`src/` and `main.py`)
- Executable Google Colab notebook (`notebooks/SalesVision_Analysis.ipynb`)
- Cleaned dataset and exported CSV/text reports (`outputs/`)
- Eight analytical visualizations (`outputs/charts/`)
- Unit tests (`tests/`) and documentation (`README.md`)
- GitHub repository (`SalesVision-Pro`), LinkedIn post, and Codomax submission

---

## Documentation & Submission Deliverables

- **Final Reports:** [PROJECT_FINAL_REPORT.md](PROJECT_FINAL_REPORT.md), [BUSINESS_INSIGHTS_REPORT.md](BUSINESS_INSIGHTS_REPORT.md), [MODEL_EVALUATION_REPORT.md](MODEL_EVALUATION_REPORT.md), [DATA_QUALITY_REPORT.md](DATA_QUALITY_REPORT.md), [TECHNICAL_DOCUMENTATION.md](TECHNICAL_DOCUMENTATION.md)
- **Guides:** [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md), [USER_GUIDE.md](USER_GUIDE.md)
- **QA & Risk:** [outputs/reports/FINAL_TEST_REPORT.md](outputs/reports/FINAL_TEST_REPORT.md), [FINAL_RISK_REGISTER.md](FINAL_RISK_REGISTER.md), [PROJECT_COMPLETION_AUDIT.md](PROJECT_COMPLETION_AUDIT.md), [GITHUB_RELEASE_CHECKLIST.md](GITHUB_RELEASE_CHECKLIST.md)
- **Portfolio & Submission:** [PORTFOLIO_SUMMARY.md](PORTFOLIO_SUMMARY.md), [RESUME_PROJECT_DESCRIPTION.md](RESUME_PROJECT_DESCRIPTION.md), [PROJECT_PRESENTATION.md](PROJECT_PRESENTATION.md), [PROJECT_DEMO_SCRIPT.md](PROJECT_DEMO_SCRIPT.md), [PROJECT_SCREENSHOTS.md](PROJECT_SCREENSHOTS.md), [PROJECT_VIVA_QUESTIONS.md](PROJECT_VIVA_QUESTIONS.md), [SUBMISSION_PACKAGE/SUBMISSION_INDEX.md](SUBMISSION_PACKAGE/SUBMISSION_INDEX.md)

## Note on Implementation Status

All local work across Phases 1–16 and 18 plus the redesigned 7-page Streamlit web app is complete and verified (`143 passed` in `pytest`, clean `compileall`, `main.py` exit `0`, `35/35` Pillow-verified PNGs, executed `SalesVision_Analysis.ipynb`, `0` secrets / personal path leaks, raw dataset SHA-256 unchanged, restricted dataset CSVs excluded from Git and `SUBMISSION_PACKAGE/`). GitHub commit/push (Phase 17) has **not** been performed.
