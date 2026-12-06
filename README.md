# E-commerce Performance Reporting & Forecasting System

An end-to-end analytics project on the **Olist Brazilian E-Commerce Public Dataset**: relational SQL modelling, KPI engineering, data-quality controls, executive reporting, seller scorecards, delivery-vs-review analysis and a backtested monthly GMS forecast.

> **Data integrity:** the source dataset is not bundled and no results are invented. Download the Olist CSVs into `data/raw/`; every figure is calculated from them when you run the pipeline.

## Key results
_Fill this in after you run the pipeline (numbers come from `outputs/pipeline_run.json`, `gold_*.csv` and `forecast_backtest_summary.csv`)._

| | |
|---|---|
| Period (complete months) | Jan 2017 - Aug 2018 |
| GMS / orders / AOV | _R$ ... / ... / R$ ..._ |
| Late delivery rate | _..%_ |
| Avg review: on-time vs 8+ days late | _.. vs .._ |
| Top category / top state | _.. / .._ |
| Best forecast method (rolling-origin WAPE) | _.. (..%)_ |

Dashboard screenshots: add images from `outputs/screenshots/` here.

## Business questions
1. How are GMS, orders, average order value (AOV) and item volume trending?
2. Which categories, states and sellers contribute most to merchandise sales?
3. What share of orders were delivered late, and how does delivery performance relate to reviews? (`gold_delivery_vs_reviews.csv`, dashboard tab "Delivery vs reviews")
4. Which sellers miss their targets on GMS, on-time delivery and review score?
5. What is the next-quarter monthly GMS outlook, and how reliable is the method? (rolling-origin backtest)

## Metric definitions
- **GMS (BRL):** sum of item `price` for orders with a valid purchase timestamp and status `delivered`, `shipped`, `invoiced`, `processing` or `approved`, within the analysis window. A merchandise-value proxy: excludes freight, not net revenue.
- **Analysis window:** 2017-01 to 2018-08 (`config/targets.json`). Late 2016 and Sept-Oct 2018 contain only a handful of orders, so including them would distort trends and forecasts.
- **Orders:** distinct eligible `order_id`. **AOV:** GMS / orders.
- **Late delivery rate:** delivered orders delivered after the estimated date / delivered orders with both dates.
- **Review score:** review scores averaged per order first (some orders have several reviews), then averaged.
- **Seller scorecard:** each seller is checked on three criteria: average monthly GMS >= target, late delivery rate <= max, average review >= min (late rate uses delivered items only). **GREEN** = 0 criteria failed, **AMBER** = 1, **RED** = 2+. Targets are planning assumptions in `config/targets.json`, not Olist facts.

## Dataset
Download the 9 CSVs from [Kaggle - Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `data/raw/`: orders, order_items, customers, order_payments, order_reviews, products, sellers, geolocation, and `product_category_name_translation.csv`. The data covers 2016-2018, so the forecast demonstrates a validated workflow, not a current business outlook.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: py -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/run_pipeline.py        # Gold CSVs, Excel, PowerPoint, forecast, backtest
python scripts/validate_kpis.py       # reconciles every Gold table to raw item prices
python scripts/evaluate_forecast.py   # standalone rolling-origin evaluation
streamlit run app/dashboard.py
```

## PostgreSQL workflow
Create a database (e.g. `olist_analytics`), then from the repo root:
```bash
psql -d olist_analytics -f sql/01_create_tables.sql
psql -d olist_analytics -f sql/00_load_data.sql          # \copy loads data/raw/*.csv
psql -d olist_analytics -f sql/02_constraints_indexes.sql  # PKs/FKs fail if duplicates/orphans exist
psql -d olist_analytics -f sql/03_analytics_views.sql
psql -d olist_analytics -f sql/05_star_schema.sql
psql -d olist_analytics -f sql/04_validation.sql         # reconciliation diffs must all be 0.00
```
The SQL views apply the same eligibility rules and window as the Python pipeline; reconciliation totals match.

## Forecasting methodology
Total monthly GMS has only 20 complete months, too few for seasonal Holt-Winters (needs two full cycles). The pipeline therefore backtests three methods with a **rolling-origin evaluation** (train on >= 12 months, forecast 2, roll forward) - seasonal naive, damped-trend Holt, and 3-month moving average - and uses the one with the lowest pooled WAPE for the total. Categories with >= 12 months of sales use the same method; sparse categories fall back to a 3-month moving average. Results: `outputs/forecast_backtest_summary.csv` and `forecast_backtest_detail.csv`. Treat category forecasts cautiously.

## Outputs (`outputs/`, git-ignored)
`gold_monthly_kpis`, `gold_category_kpis`, `gold_category_monthly_kpis`, `gold_region_kpis`, `gold_region_monthly_kpis`, `gold_seller_scorecard`, `gold_delivery_vs_reviews`, `data_quality_report`, `monthly_gms_forecast`, `forecast_backtest_summary`, `forecast_backtest_detail` (CSV); `executive_report.xlsx`; `executive_summary.pptx`; `pipeline_run.json`.

## Power BI
Build steps and DAX are in `powerbi/BUILD_GUIDE.md` and `powerbi/measures.dax`. A `.pbix` must be built in Power BI Desktop; add screenshots to `outputs/screenshots/` once done.

## Modelling choices
- GMS is aggregated at item grain before any dimension join, so payments/reviews cannot fan out revenue.
- Payments are not used for GMS (multiple payment rows per order; payment value is not merchandise price).
- Geolocation is retained in the source layer but not needed for reporting.
- Canceled/unavailable orders are excluded; no customer-level personal data appears in Gold outputs.

## Repository layout
```text
app/         Streamlit dashboard (filters: month range, category, state)
config/      KPI targets, analysis window, eligibility rules
data/raw/    Kaggle CSVs (git-ignored)
outputs/     Generated reports (git-ignored)
powerbi/     DAX measures and build guide
sql/         PostgreSQL load, DDL, views, star schema, validation
scripts/     Pipeline, forecasting, evaluation, reconciliation
docs/        Data dictionary and walkthrough
```

## Resume bullet
Use the version that is true when you apply:

- **Now (Python/SQL/Streamlit):** Built an end-to-end e-commerce reporting and forecasting system on 100K+ Olist orders using Python, PostgreSQL and Streamlit; engineered GMS/AOV/delivery/review KPIs reconciled across five aggregations, automated data-quality checks and Excel/PowerPoint reporting, and selected a GMS forecasting method via rolling-origin backtesting.
- **After the Power BI dashboard is built:** add "...and a four-page Power BI dashboard with seller RAG scorecards."

Dataset attribution: Olist, *Brazilian E-Commerce Public Dataset*, Kaggle. Check the dataset license before redistribution. The raw data is intentionally not committed.
