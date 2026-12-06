# Project walkthrough and interview explanation

## Architecture
Source CSVs → raw relational layer → quality checks → item-grain/order-grain transformations → Gold KPI marts → Excel/PPT/Streamlit/Power BI → forecast.

## Why star-schema thinking matters
- Fact order items: one row per order line; additive price and freight measures.
- Fact orders: one row per order; delivery status, dates, order-level review.
- Dimensions: customer, product/category, seller, date, region.
- Never join payments and order items before summing item price: an order can have multiple payment rows and multiple item rows, multiplying GMS.

## Why two grains?
GMS is naturally additive at item grain. Delivery and order count are order-grain metrics. Reviews can have multiple records per order, so review scores are averaged per order before joining. This prevents fan-out.

## GMS caveat
Olist does not publish an Amazon-specific GMS definition. This project defines a transparent proxy as the sum of item prices for eligible order statuses, excluding freight. State this definition in interviews rather than claiming it is Olist's official accounting metric.

## Forecast caveat
The data ends in 2018 and only 20 months are complete (Jan 2017 - Aug 2018), so seasonal Holt-Winters is not supportable. The forecast is a workflow and validation exercise: three methods are compared with a rolling-origin backtest (WAPE) and the best one is used. Be ready to explain why seasonal Holt-Winters was rejected, why late-2016 and Sept-Oct 2018 were excluded, and that the winning method's error is still material.

## Suggested demo
1. Show SQL tables, keys, indexes and views.
2. Explain the fan-out problem and how item GMS is aggregated before dimension joins.
3. Run the pipeline and open the data-quality report.
4. Filter the Streamlit dashboard by month, category and state; show the delivery-vs-review tab (late deliveries cut review scores sharply).
5. Show the seller scorecard: three criteria (monthly GMS, late rate, review) and the GREEN/AMBER/RED rule.
6. Explain forecast method and limitations.
