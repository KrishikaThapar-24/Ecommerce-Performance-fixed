# Power BI build guide
1. Run `python scripts/run_pipeline.py` first (and `python scripts/validate_kpis.py` to confirm reconciliation).
2. Get Data -> Text/CSV, import from `outputs/`: `gold_monthly_kpis`, `gold_category_monthly_kpis`,
   `gold_region_monthly_kpis`, `gold_seller_scorecard`, `gold_delivery_vs_reviews`, `monthly_gms_forecast`,
   `forecast_backtest_summary`, `data_quality_report`.
3. Set `month` columns to Date and BRL columns to Fixed decimal. Percent columns (`late_delivery_rate`,
   `attainment_pct`, `pct_1_2_star`, `gms_share`) to Percentage.
4. Create a `Date` table (`Date = CALENDAR(DATE(2017,1,1), DATE(2018,12,31))`), mark it as the date table, and
   relate `Date[Date]` to `gold_monthly_kpis[month]`, `gold_category_monthly_kpis[month]`,
   `gold_region_monthly_kpis[month]` and `monthly_gms_forecast[month]` (many-to-one).
5. Add every measure from `measures.dax` (fix the `'Date'` table name in `GMS MoM %` if you named it differently).
6. Build four pages:
   - **Executive overview:** KPI cards (GMS, Orders, AOV, Late %, Review), monthly GMS line with forecast, month slicer.
   - **Category & region:** top-10 category bar, state map/bar, slicers for category and state.
   - **Delivery vs reviews:** bar of avg review score by `delivery_bucket`, card of 1-2 star share for 8+ days late.
   - **Seller scorecard:** table with conditional formatting on `rag_status` (GREEN/AMBER/RED), RAG counts, attainment.
   - (optional) **Data health:** checks passed/failed from `data_quality_report`.
7. Export 3-4 page screenshots to `outputs/screenshots/` (this folder is tracked) and reference them in the README.
8. Save as `Olist_Performance_Dashboard.pbix`. `.pbix` is git-ignored by default; remove that line from
   `.gitignore` if you want to commit it (files over 100 MB need Git LFS).
