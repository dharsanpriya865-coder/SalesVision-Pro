# SalesVision Pro – Submission Package Index

This folder contains all self-contained academic/internship submission deliverables for **SalesVision Pro**. **No restricted dataset CSV files** (`Sample_Superstore.csv`, `superstore_cleaned.csv`, `superstore_preprocessed.csv`) are included.

## Included Documents
- `00_PROJECT_OVERVIEW.md` — Repository README & architecture overview
- `01_FINAL_PROJECT_REPORT.md` — Complete final project report (Markdown source)
- `SalesVision_Pro_Final_Report.docx` — Formatted Word document version of the final report (generated via `python-docx 1.2.0`)
- `02_BUSINESS_INSIGHTS_REPORT.md` — Executive KPIs, discount cliff & recommendations
- `03_MODEL_EVALUATION_REPORT.md` — Chronological forecasting methodology & MAE/RMSE comparison
- `04_DATA_QUALITY_REPORT.md` — Raw vs. cleaned reconciliation & documented limitations
- `05_PRESENTATION_OUTLINE_10_SLIDES.md` — 10-slide presentation deck content
- `06_DEMO_SCRIPT_5_MIN.md` — 5-minute timed presentation script
- `07_INSTALLATION_GUIDE.md` — Local & Google Colab setup instructions
- `08_USER_GUIDE.md` — End-to-end execution guide
- `09_TEST_REPORT.md` — Full `pytest` (`86 passed`) & `compileall` validation report
- `10_RISK_REGISTER.md` — Comprehensive risk register (categories A–O)
- `11_SCREENSHOTS_INDEX.md` — Complete visual index of all 35 generated PNGs
- `12_RESUME_DESCRIPTION.md` — ATS-friendly resume bullets & summary
- `13_VIVA_QUESTIONS.md` — 20 viva questions with concise answers
- `14_GITHUB_RELEASE_CHECKLIST.md` — Pre-release checklist & manual publishing commands

## Subfolders
- `screenshots/` — `6` genuine Pillow-verified PNG dashboards & key charts
- `reports/` — `6` compact executive CSV/TXT summary reports (no raw/cleaned datasets)

## PDF / PPTX Format Limitation
Local Python packages `reportlab`, `fpdf`, `weasyprint`, and `python-pptx` are **not installed** in this environment. Accordingly, this package provides a real `.docx` final report (`python-docx 1.2.0`) plus clean Markdown source files for the presentation outline (`05_PRESENTATION_OUTLINE_10_SLIDES.md`) and all other documents, which can be exported to PDF or PowerPoint directly in Word/Google Docs/PowerPoint.
