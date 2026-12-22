# SalesVision Pro – Data Quality Report

**Raw File:** `data/raw/Sample_Superstore.csv` (`cp1252`, `2,287,806` bytes, SHA-256 `58fb59c63089e564d835e4aabe19d371757de1137a5bf1888243ae386c4b7a97`)  
**Cleaned File:** `data/processed/superstore_cleaned.csv` (`UTF-8`, `9,993 × 21`)  
**Preprocessed File:** `data/processed/superstore_preprocessed.csv` (`UTF-8`, `9,993 × 28`)  
**Audit Log:** `outputs/reports/data_cleaning_audit.csv` (`737` entries)

---

## 1. Raw vs. Cleaned Reconciliation

| Metric | Raw Dataset | Cleaned Dataset | Delta / Reason |
| :--- | ---: | ---: | :--- |
| Row Count | `9,994` | `9,993` | `-1` exact duplicate (`Row ID 3407`) |
| Column Count | `21` | `21` | Schema preserved |
| Missing Values | `0` | `0` | No missing values |
| Total Sales | `$2,297,200.8603` | `$2,296,919.4883` | `-$281.3720` (exact duplicate) |
| Total Profit | `$286,397.0217` | `$286,409.0805` | `+$12.0588` (duplicate loss `-$12.0588`) |
| Negative-Profit Rows | `1,871` | `1,870` | Valid losses preserved (`-1` dup) |
| Zero-Profit Rows | `65` | `65` | Unchanged |
| `Postal Code` < 5 digits | `449` | `0` | Zero-padded to 5-digit strings |
| `Product Name` whitespace/NBSP | `273` cells | `0` | `\xa0`, multi-space & edge trimmed |

---

## 2. Duplicate Inspection Rules

- **Exact Duplicate Removed (`1` row):** `Row ID 3407` (`Order ID = US-2014-150119`, `Product ID = FUR-CH-10002965`, `Sales = 281.372`, `Quantity = 2`, `Discount = 0.3`, `Profit = -12.0588`) was identical to `Row ID 3406` across all business columns. Retained `3406`.
- **Distinct Split Line Items Retained & Flagged (`7` pairs / `14` rows):** Same `(Order ID, Product ID)` with **different** quantities, sales, and profits — retained as legitimate line items and flagged in `data_cleaning_audit.csv`.

---

## 3. Documented Source-Data Limitations (Not Altered)

- **`Product ID` ↔ `Product Name`:** `32` `Product ID`s map to `>1` name; `16` `Product Name`s map to `>1` ID (`1,894` unique pairs vs `1,862` IDs / `1,850` names). Handled with composite grouping in `src/product_analysis.py` and documented in `product_id_name_ambiguities.csv`.
- **Homonymous Cities:** `57` city names span multiple US states (`531` names vs `604` `(City, State)` pairs). Handled with `(City, State, Region)` keys in `src/city_analysis.py` and documented in `homonymous_city_collisions.csv`.
- **Rounding Tolerance:** Two break-even products summed to IEEE-754 `-0.0` (`~-1e-13`); loss counting applies `-1e-6` tolerance so both EDA and Product reports agree at **`304`** net-negative products.
- **Geographic Scope:** Single country (`United States`); no cost/freight separation.
