# Dataset Documentation – SalesVision Pro

## 1. Selected Dataset Overview

| Attribute | Details |
| :--- | :--- |
| **Dataset Name** | Sample – Superstore (US Retail Sales Dataset) |
| **Local Raw File** | `data/raw/Sample_Superstore.csv` (kept strictly unmodified) |
| **Direct Download URL** | `https://huggingface.co/s-a-n-08/superstoredataset1/resolve/main/Sample%20-%20Superstore.csv` |
| **Original Publisher / Origin** | Tableau Software (now Salesforce) – Sample Superstore retail benchmark dataset |
| **Canonical Mirror Reference** | [Kaggle – Superstore Dataset](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final) |
| **License & Usage Notes** | Tableau proprietary sample data provided freely for education, training, product demonstration, and non-commercial portfolio projects. It does **not** carry a formal open-source license (e.g., MIT / CC BY) and is not intended for commercial resale. |
| **Authenticity Note** | This dataset is a widely adopted, publicly distributed retail benchmark dataset (not fabricated by this project). It is originally an illustrative sample dataset published by Tableau rather than an anonymized live merchant transaction log. |
| **File Format & Encoding** | CSV, `cp1252` (Windows-1252). Fails strict UTF-8 decoding at byte `0xa0` (position 2944). |
| **File Size** | `2,287,806` bytes (~2.18 MiB) |
| **SHA-256 Checksum** | `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97` |
| **Dimensions** | `9,994` rows × `21` columns |
| **Order Date Range** | `2014-01-03` to `2017-12-30` (4 full calendar years) |
| **Ship Date Range** | `2014-01-07` to `2018-01-05` |
| **Download Date** | `2026-12-22` |

---

## 2. Dataset Selection Rationale

Three well-known public retail datasets were evaluated during Phase 2:

| Dataset | Records | Time Span | Key Strengths | Limitations for SalesVision Pro |
| :--- | :--- | :--- | :--- | :--- |
| **Sample – Superstore** *(Selected)* | 9,994 | 4 years (2014–2017) | Covers every required SalesVision Pro module in one lightweight CSV: dates, orders, customers, segments, cities, states, regions, categories, sub-categories, products, sales, quantity, discount, and profit. | Illustrative sample data from Tableau; no formal OSS license. |
| **UCI Online Retail (ID: 352)** | ~541,909 | 1 year (Dec 2010–Dec 2011) | Genuine UK retail transactions; official UCI repository; CC BY 4.0 license. | No `City`, `Category`, or `Profit` columns; barely 1 year of history limits YoY comparisons. |
| **Olist Brazilian E-Commerce** | ~100,000 orders | ~2 years (2016–2018) | Genuine Brazilian e-commerce data; CC BY-NC-SA 4.0; multi-table relational CSVs. | Requires Kaggle authentication for the official download; 9 large files (~100 MB+); no `Profit` column. |

**Decision:** **Sample – Superstore** was selected because it directly supports all 10 SalesVision Pro modules—including multi-year/monthly trends, product & category performance, city/regional analysis, customer repeat purchasing, and profitability analysis.

---

## 3. Data Dictionary (21 Columns)

| # | Column Name | Raw Dtype | Description | Example / Cardinality |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `Row ID` | `int64` | Unique sequential row identifier | `1` – `9994` (9,994 unique) |
| 2 | `Order ID` | `str` | Unique identifier for a customer order | `CA-2016-152156` (5,009 unique) |
| 3 | `Order Date` | `str` | Date the order was placed (`M/D/YYYY`) | `11/8/2016` (1,237 unique dates) |
| 4 | `Ship Date` | `str` | Date the order was shipped (`M/D/YYYY`) | `11/11/2016` (1,334 unique dates) |
| 5 | `Ship Mode` | `str` | Shipping class selected for the order | 4 modes (`First Class`, `Same Day`, `Second Class`, `Standard Class`) |
| 6 | `Customer ID` | `str` | Unique customer identifier | `CG-12520` (793 unique) |
| 7 | `Customer Name` | `str` | Customer full name | `Claire Gute` (793 unique) |
| 8 | `Segment` | `str` | Customer market segment | 3 segments (`Consumer`, `Corporate`, `Home Office`) |
| 9 | `Country` | `str` | Country of delivery | 1 value (`United States`) |
| 10 | `City` | `str` | Delivery city | `Henderson` (531 unique) |
| 11 | `State` | `str` | Delivery state or federal district | `Kentucky` (49 unique incl. `District of Columbia`) |
| 12 | `Postal Code` | `int64` | 5-digit US ZIP code (leading zeros stripped as int) | `1040` – `99301` (631 unique) |
| 13 | `Region` | `str` | US sales region | 4 regions (`Central`, `East`, `South`, `West`) |
| 14 | `Product ID` | `str` | Unique product SKU identifier | `FUR-BO-10001798` (1,862 unique) |
| 15 | `Category` | `str` | Top-level product category | 3 categories (`Furniture`, `Office Supplies`, `Technology`) |
| 16 | `Sub-Category` | `str` | Detailed product sub-category | 17 sub-categories (e.g., `Bookcases`, `Chairs`, `Labels`) |
| 17 | `Product Name` | `str` | Product display name | 1,850 unique |
| 18 | `Sales` | `float64` | Line-item revenue after discount (USD) | `0.444` – `22,638.48` (5,825 unique) |
| 19 | `Quantity` | `int64` | Units ordered in the line item | `1` – `14` (mean `3.79`) |
| 20 | `Discount` | `float64` | Discount fraction applied (`0.0` to `0.8`) | `0.0` – `0.8` (mean `0.156`) |
| 21 | `Profit` | `float64` | Line-item profit or loss (USD) | `-6,599.978` – `8,399.976` (mean `28.66`) |

---

## 4. Initial Data Quality & Validation Results

All checks were executed **read-only** against `data/raw/Sample_Superstore.csv` using `cp1252` encoding.

### Completeness & Integrity
- **Missing / null values:** `0` across all 21 columns.
- **Unparseable dates:** `0` in `Order Date`, `0` in `Ship Date`.
- **Invalid ship chronology (`Ship Date < Order Date`):** `0` rows.

### Duplicates Found
- **Exact duplicates (all 21 columns):** `0` (because `Row ID` is strictly unique 1–9994).
- **Exact duplicates (excluding `Row ID`):** **`1` duplicate transaction pair**:
  - `Row ID` `3406` & `3407` | `Order ID`: `US-2014-150119` | `Product ID`: `FUR-CH-10002965` | `City`: `Columbus`, `Ohio` | `Sales`: `281.372` | `Quantity`: `2` | `Discount`: `0.3` | `Profit`: `-12.0588`.
- **Duplicate `(Order ID, Product ID)` pairs:** `8` pairs (to be inspected carefully in Phase 4 to distinguish true duplicates from multi-line items with different quantities/prices):
  - `CA-2015-103135` / `OFF-BI-10000069`
  - `CA-2016-129714` / `OFF-PA-10001970`
  - `CA-2016-137043` / `FUR-FU-10003664`
  - `CA-2016-140571` / `OFF-PA-10001954`
  - `CA-2017-118017` / `TEC-AC-10002006`
  - `CA-2017-152912` / `OFF-ST-10003208`
  - `US-2014-150119` / `FUR-CH-10002965`
  - `US-2016-123750` / `TEC-AC-10004659`

### Formatting & Data Type Issues (to address in Phase 4)
- **Encoding:** File requires `cp1252` (contains `278` `Product Name` entries with non-ASCII characters).
- **Whitespace:** `16` rows in `Product Name` contain leading/trailing whitespace.
- **Postal Code formatting:** `449` rows have `Postal Code < 10000` (4-digit integers missing leading zeros for East Coast ZIP codes). Load as string and zero-pad to 5 digits.
- **Date columns:** `Order Date` and `Ship Date` are stored as strings and must be converted to `datetime64`.
- **Product ID vs. Name cardinality:** `1,862` unique `Product ID` values vs. `1,850` unique `Product Name` values (some product names map to multiple IDs).

### Numeric Value Distribution & Validity
| Column | Min | 25% | Median | Mean | 75% | Max | Std Dev | Negative | Zero |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Sales` | `0.444` | `17.280` | `54.490` | `229.858` | `209.940` | `22,638.480` | `623.245` | `0` | `0` |
| `Quantity` | `1` | `2` | `3` | `3.790` | `5` | `14` | `2.225` | `0` | `0` |
| `Discount` | `0.000` | `0.000` | `0.200` | `0.156` | `0.200` | `0.800` | `0.206` | `0` | `4,798` |
| `Profit` | `-6,599.978` | `1.729` | `8.667` | `28.657` | `29.364` | `8,399.976` | `234.260` | `1,871` | `65` |

> **Note:** Negative `Profit` values (`1,871` rows) represent valid loss-making transactions (typically tied to high discounts), **not** invalid records—do not remove them during cleaning.

---

## 5. Preservation Policy

`data/raw/Sample_Superstore.csv` must remain **unchanged** throughout the project. All cleaned, transformed, and derived datasets will be saved to `data/processed/` or `outputs/cleaned_data/` in later phases.
