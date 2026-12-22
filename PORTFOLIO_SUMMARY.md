# SalesVision Pro – Portfolio Summary

**Project:** SalesVision Pro – Retail Sales Analytics, Business Intelligence & Forecasting  
**Role:** Solo Developer / Data Analyst (Academic & Internship Project – Codomax AI & ML Module 02)  
**Tech Stack:** Python 3, Pandas, NumPy, Scikit-learn, Matplotlib, Seaborn, Pillow, Pytest, Google Colab, Git

---

## Problem Statement
Raw retail transaction files frequently mix formatting anomalies, duplicate records, ambiguous product/city keys, and heavy discounting that erodes profit despite strong top-line revenue. SalesVision Pro delivers an end-to-end, test-backed Python analytics pipeline that converts raw sales CSV data into audited business intelligence and leak-free monthly sales forecasts.

## What I Built
- **Modular 12-module Python package (`src/`)** orchestrated by `main.py` (~14s runtime) plus a Google Colab-compatible notebook (`notebooks/SalesVision_Analysis.ipynb`, 25 cells / 12 executed code cells).
- **Audited Data Quality Pipeline:** Normalized `cp1252` text (`\xa0`, repeated spaces, edge whitespace), zero-padded `449` East Coast ZIP codes, removed `1` exact duplicate (`Row ID 3407`), retained `7` legitimate split line items, and preserved `1,870` valid loss-making transactions (`737` audit log entries).
- **Key-Safe Analytics:** Resolved `57` homonymous city-name collisions using `(City, State, Region)` (`604` pairs) and preserved `32` colliding `Product ID`s / `16` shared names using `(Product ID, Product Name, Category, Sub-Category)` (`1,894` pairs).
- **Customer RFM & Business Intelligence:** Built descriptive quintile RFM segmentation (`793` customers, snapshot `2017-12-31`), quantified the discount-profit cliff (`Discount >= 30%` → `96.77%` loss rate, `-$135,364.00` net profit), and linked `8` quantified risks to `7` actionable recommendations.
- **Leak-Free Forecasting:** Implemented strict chronological validation (`2015–2016` train → `2017` holdout) with causal lag/rolling features, comparing `5` models on MAE and RMSE (`Random Forest`: RMSE `$14,994.15` vs `Seasonal Naive`: RMSE `$18,985.70`).
- **Executive Dashboards & QA:** Generated `35` Pillow-verified PNG charts (including `4` 2×2 dashboards), automated `pytest` suites, and clean privacy/licensing hygiene (restricted sample CSV excluded via `.gitignore`).

## Note on Scope
Academic/portfolio project built on Tableau's public Sample Superstore benchmark dataset (`United States`, `2014–2017`). No claims of commercial deployment, live revenue recovery, or external users are made.
