# SalesVision Pro – 20 Viva Questions & Simple Answers

**1. What is the main goal of SalesVision Pro?**  
To turn raw retail sales data into clean, reliable business insights, executive dashboards, and leak-free monthly sales forecasts using Python.

**2. Which dataset did you use and why?**  
Tableau's public *Sample – Superstore* US retail dataset (`9,994` rows × `21` columns, `2014–2017`). It supports every required module—time trends, products, categories, cities, customers, discounts, and profit—in one lightweight CSV.

**3. Why did the raw CSV fail with UTF-8 encoding?**  
`Product Name` contains `cp1252` characters (like non-breaking spaces `\xa0`). Loading explicitly with `encoding="cp1252"` reads it cleanly, and cleaned outputs are saved as standard `UTF-8`.

**4. How did you handle duplicate rows?**  
I removed `1` exact duplicate transaction (`Row ID 3407`, identical to `3406` across all business columns). I **kept and flagged** `7` other `(Order ID, Product ID)` pairs because they had different quantities, sales, and profits.

**5. Why didn't you remove negative profit rows?**  
Negative profits (`1,870` rows) are genuine loss-making sales—mostly caused by heavy discounts—not data corruption. Removing them would falsely inflate profitability.

**6. Why did you convert `Postal Code` to a 5-digit string?**  
Pandas reads numeric ZIP codes as integers, dropping leading zeros for `449` East Coast records (e.g., `01040` becomes `1040`). Zero-padding as text preserves real ZIP codes.

**7. What is the difference between line-item mean sales and AOV?**  
Line-item mean sales (`$229.86`) averages individual rows. True **Average Order Value** (`$458.56`) divides total sales (`$2,296,919.49`) by distinct orders (`5,009`).

**8. How did you calculate profit margin?**  
Revenue-weighted: `sum(Profit) / sum(Sales) * 100` (`12.47%`), rather than averaging row margins, which gets distorted by tiny sales amounts.

**9. Why did you group cities by `(City, State)` instead of just `City`?**  
Because `57` city names appear in multiple states (like Springfield and Columbia in 4 states each). Grouping by `(City, State)` yields `604` distinct cities instead of merging `531` names incorrectly.

**10. What ambiguity did you find between `Product ID` and `Product Name`?**  
`32` `Product ID`s map to multiple product names, and `16` names map to multiple IDs. Grouping by `(Product ID, Product Name, Category, Sub-Category)` preserves all `1,894` distinct records without losing or inventing mappings.

**11. What is the biggest business finding in the data?**  
The **discount cliff**: `0%` discount orders earn `29.51%` margin with `0%` losses, while `Discount >= 30%` has a `96.77%` loss rate (`-$135,364.00` net profit).

**12. Which category and sub-category perform worst?**  
`Furniture` has the lowest category margin (`2.49%`). `Tables` (`-$17,725.48`), `Bookcases` (`-$3,472.56`), and `Supplies` (`-$1,189.10`) are net-negative sub-categories.

**13. Why is Spearman correlation much stronger than Pearson for `Discount` vs `Profit`?**  
The relationship is strongly skewed and nonlinear (`Sales` skew `12.97`). Spearman measures monotonic rank correlation (`-0.5432`) and captures the threshold drop much better than linear Pearson (`-0.2195`).

**14. What is RFM analysis and why did you mark it "descriptive only"?**  
RFM scores each customer on **Recency**, **Frequency**, and **Monetary** spend (1–5) as of a fixed snapshot (`2017-12-31`). Because it uses all orders up to that date, using it to predict an *earlier* order would cause future-data leakage.

**15. How did you handle RFM ties?**  
Using `rank(method="first")` inside `pd.qcut(q=5)` prevents duplicate-edge crashes. I also documented the limitation that identical frequencies (`4`, `5`, `7` orders) can fall into adjacent bins.

**16. How did you prevent data leakage in ML preprocessing?**  
In `src/data_preprocessing.py`, `ColumnTransformer` uses `remainder="drop"`, excludes IDs, targets, constant `Country`, and post-shipment columns, and fits imputers/scalers/encoders **only** on the training split.

**17. How did you split data for monthly sales forecasting?**  
Strictly **chronologically** (no random shuffling): `2014` initializes `lag_12`, `2015–2016` (`24` months) trains the models, and `2017` (`12` months) is the unseen holdout. All lag/rolling features use `shift(>=1)`.

**18. Which forecasting model performed best, and what are its metrics?**  
`Random Forest (Lag + Calendar)` achieved **MAE `$11,990.81`** and **RMSE `$14,994.15`**, beating `Seasonal Naive (Lag 12)` (`RMSE $18,985.70`) and `Ridge Regression` (`RMSE $19,588.04`).

**19. Why is `Sample_Superstore.csv` excluded from Git via `.gitignore`?**  
It is Tableau proprietary sample data without a formal open-source license, so excluding it avoids unauthorized redistribution while documenting the download source in `data/DATASET_INFO.md`.

**20. How do you know the code and charts are reliable?**  
The entire pipeline runs end-to-end via `python main.py`, compiles cleanly with `compileall`, passes automated `pytest` suites covering calculations/leakage/privacy/notebook integrity, verifies every PNG with Pillow (`35/35`), and checks the raw CSV SHA-256 remains unchanged.
