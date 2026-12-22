# SalesVision Pro – Business Insights Report

**Data Basis:** `data/processed/superstore_cleaned.csv` (`9,993` rows, `2014-01-03` to `2017-12-30`)  
**Source Artifacts:** `outputs/reports/business_insights.txt`, `kpi_summary.csv`, `business_risks.csv`, `business_recommendations.csv`

---

## 1. Key Performance Scorecard

| Metric | Value | Notes |
| :--- | ---: | :--- |
| Total Sales | `$2,296,919.49` | Retained transactions after removing 1 exact duplicate |
| Total Profit | `$286,409.08` | Includes `1,870` valid loss-making rows (`-$156,119.23`) |
| Profit Margin | `12.47%` | Revenue-weighted (`Profit / Sales * 100`) |
| Unique Orders | `5,009` | Distinct `Order ID` values |
| Average Order Value (AOV) | `$458.56` | Order-level (`Total Sales / Unique Orders`) |
| Units Sold | `37,871` | Sum of `Quantity` |
| Unique Customers | `793` | `781` repeat customers (`98.49%`) |
| Top 20% Customer Revenue Share | `48.14%` | Top `159` customers |

---

## 2. Discount Cliff & Profitability Analysis

| Discount Band | Line Items | Total Sales | Total Profit | Margin % | Loss Rate % |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `0% (No Discount)` | `4,798` | `$1,087,908.47` | `$320,987.60` | `29.51%` | `0.00%` |
| `1%–20% (Low)` | `3,803` | `$846,522.24` | `$100,785.47` | `11.91%` | `13.75%` |
| `21%–40% (Moderate-High)` | `459` | `$233,856.53` | `-$35,805.41` | `-15.31%` | `90.20%` |
| `>40% (Deep)` | `933` | `$128,632.25` | `-$99,558.59` | `-77.40%` | `100.00%` |

- Combined **`Discount >= 30%`**: `1,392` line items, **`96.77%` loss rate**, **`-$135,364.00`** net profit on `$362,488.78` sales.

---

## 3. Product, Category, Regional & City Insights

- **Categories:** `Technology` (`$836,154.03`, `17.40%` margin), `Office Supplies` (`$719,047.03`, `17.04%`), `Furniture` (`$741,718.42`, **`2.49%`** margin, `17.39%` avg discount).
- **Net-Negative Sub-Categories:** `Tables` (`-$17,725.48`, `-8.56%`), `Bookcases` (`-$3,472.56`, `-3.02%`), `Supplies` (`-$1,189.10`, `-2.55%`).
- **Top Product by Sales:** `Canon imageCLASS 2200 Advanced Copier [TEC-CO-10004722]` (`$61,599.82`).
- **Worst Product by Profit:** `Cubify CubeX 3D Printer Double Head Print [TEC-MA-10000418]` (`-$8,879.97`).
- **Net-Negative Products:** `304` of `1,894` distinct `(Product ID, Product Name)` pairs; `163` high-sales/low-profit SKUs (`$655,010.07` sales, `-$61,195.82` profit).
- **Regions:** `West` (`$725,457.82`, `14.94%`), `East` (`$678,499.87`, `13.49%`), `South` (`$391,721.90`, `11.93%`), `Central` (`$501,239.89`, **`7.92%`**, `24.04%` avg discount).
- **Cities (`604` `(City, State)` pairs):** Best `New York City, New York` (`$256,368.16` sales, `$62,036.98` profit, `24.20%` margin). Worst `Philadelphia, Pennsylvania` (`-$13,837.77`, `-12.69%`), `Houston, Texas` (`-$10,153.55`), `San Antonio, Texas` (`-$7,299.05`). `138` loss-making cities (`-$104,900.34`).

---

## 4. Customer Segment & RFM Findings

- **Segments:** `Consumer` (`$1,161,401.34`, `11.55%`), `Corporate` (`$706,146.37`, `13.03%`), `Home Office` (`$429,371.78`, `14.05%`).
- **RFM Snapshot (`2017-12-31`, descriptive only):**
  - `Champions` (`92`, `11.60%`): `$478,518.79` (`20.83%` sales share)
  - `Loyal Customers` (`151`, `19.04%`): `$391,314.90` (`17.04%`)
  - `At Risk (High Frequency + High Value)` (`126`, `15.89%`): `$556,527.14` (`24.23%` historical sales)

---

## 5. Prioritized Evidence-Based Recommendations

1. **`REC-01` (P1 – Critical):** Approval guardrails for discounts `>20%`; audit `30%–80%` discounting via A/B pilots (do not assume 100% loss recovery).
2. **`REC-02` (P1 – Critical):** Review landed costs & pricing for `Tables`, `Bookcases`, and `Supplies` before scaling volume.
3. **`REC-03` (P1 – High):** City-level margin turnaround in `Philadelphia, PA`, `Houston, TX`, `San Antonio, TX`, and other high-loss `(City, State)` pairs.
4. **`REC-04` (P2 – High):** Targeted retention/win-back for `126` `At Risk` RFM customers without deep margin-eroding discounts.
5. **`REC-05` (P2 – Medium):** Benchmark `West`/`East` discounting and category mix practices into `Central`.
6. **`REC-06` (P2 – Medium):** Reprice/bundle `163` high-sales/low-profit SKUs (`$655k` revenue, `-$61k` net profit).
7. **`REC-07` (P3 – Medium):** Standardize master `Product ID` catalog and enforce `(City, State)` composite keys in BI reporting.

> **Caveat:** The dataset does not separate unit COGS from freight cost, and no guaranteed ROI figures are claimed.
