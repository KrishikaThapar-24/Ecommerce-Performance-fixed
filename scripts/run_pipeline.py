"""Olist e-commerce performance pipeline: quality checks -> Gold marts -> forecast -> reports."""
from pathlib import Path
import json, sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forecasting as fc

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
CFG = json.loads((ROOT / "config" / "targets.json").read_text(encoding="utf-8"))
OUT.mkdir(exist_ok=True)

WINDOW_START = pd.Period(CFG["analysis_start_month"], "M").to_timestamp()
WINDOW_END = pd.Period(CFG["analysis_end_month"], "M").to_timestamp() + pd.offsets.MonthBegin(1)  # exclusive
WINDOW_MONTHS = pd.date_range(WINDOW_START, WINDOW_END - pd.offsets.MonthBegin(1), freq="MS")

REQUIRED = {
    "orders": "olist_orders_dataset.csv", "items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv", "payments": "olist_order_payments_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv", "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv", "geolocation": "olist_geolocation_dataset.csv",
    "translation": "product_category_name_translation.csv",
}


def load_data():
    missing = [f for f in REQUIRED.values() if not (RAW / f).exists()]
    if missing:
        raise FileNotFoundError("Missing source CSVs in data/raw/: " + ", ".join(missing) +
                                "\nDownload the Olist dataset from Kaggle and extract all CSVs into data/raw/.")
    return {k: pd.read_csv(RAW / f, low_memory=False) for k, f in REQUIRED.items()}


def quality_checks(d):
    checks = []

    def add(name, passed, observed, expected, severity="ERROR"):
        checks.append({"check": name, "status": "PASS" if passed else "FAIL",
                       "observed": str(observed), "expected": str(expected), "severity": severity})

    expected_keys = {
        "orders": ("order_id",), "customers": ("customer_id",),
        "items": ("order_id", "order_item_id"), "payments": ("order_id", "payment_sequential"),
        "reviews": ("review_id", "order_id"), "products": ("product_id",),
        "sellers": ("seller_id",), "translation": ("product_category_name",),
    }
    for table, cols in expected_keys.items():
        df = d[table]
        add(f"{table}: null primary key", not df[list(cols)].isna().any().any(),
            int(df[list(cols)].isna().any(axis=1).sum()), 0)
        add(f"{table}: duplicate key", not df.duplicated(list(cols)).any(),
            int(df.duplicated(list(cols)).sum()), 0)
    for label, col, ref, refcol in [("items: orphan order IDs", "order_id", "orders", "order_id"),
                                    ("items: orphan product IDs", "product_id", "products", "product_id"),
                                    ("items: orphan seller IDs", "seller_id", "sellers", "seller_id")]:
        bad = ~d["items"][col].isin(d[ref][refcol])
        add(label, not bad.any(), int(bad.sum()), 0)
    bad = ~d["orders"].customer_id.isin(d["customers"].customer_id)
    add("orders: orphan customer IDs", not bad.any(), int(bad.sum()), 0)
    price = pd.to_numeric(d["items"].price, errors="coerce")
    add("items: negative or non-numeric price", bool((price >= 0).all()), int((~(price >= 0)).sum()), 0)
    multi = d["reviews"].groupby("order_id").review_id.nunique()
    add("reviews: orders with >1 review (averaged per order)", True, int((multi > 1).sum()),
        "informational", "INFO")
    ts = pd.to_datetime(d["orders"].order_purchase_timestamp, errors="coerce")
    outside = int(((ts < WINDOW_START) | (ts >= WINDOW_END)).sum())
    add(f"orders outside analysis window {CFG['analysis_start_month']}..{CFG['analysis_end_month']} "
        "(sparse/incomplete months, excluded)", True, outside, "informational", "INFO")
    return pd.DataFrame(checks)


def build_marts(d):
    orders = d["orders"].copy()
    items = d["items"].copy()
    for c in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
        orders[c] = pd.to_datetime(orders[c], errors="coerce")
    items["price"] = pd.to_numeric(items.price, errors="coerce").fillna(0)
    items["freight_value"] = pd.to_numeric(items.freight_value, errors="coerce").fillna(0)
    orders = orders.merge(d["customers"][["customer_id", "customer_state"]], on="customer_id", how="left")

    eligible = orders[orders.order_status.isin(CFG["eligible_order_statuses"]) &
                      orders.order_purchase_timestamp.notna() &
                      (orders.order_purchase_timestamp >= WINDOW_START) &
                      (orders.order_purchase_timestamp < WINDOW_END)].copy()

    item_enriched = items.merge(d["products"][["product_id", "product_category_name"]], on="product_id", how="left")
    item_enriched = item_enriched.merge(d["translation"], on="product_category_name", how="left")
    item_enriched["category"] = item_enriched["product_category_name_english"].fillna(
        item_enriched["product_category_name"]).fillna("unknown")
    item_enriched = item_enriched.merge(
        eligible[["order_id", "order_purchase_timestamp", "customer_state", "order_status",
                  "order_delivered_customer_date", "order_estimated_delivery_date"]],
        on="order_id", how="inner")
    item_enriched["month"] = item_enriched.order_purchase_timestamp.dt.to_period("M").dt.to_timestamp()
    item_enriched["delivered_item"] = item_enriched.order_status.eq("delivered") & \
        item_enriched.order_delivered_customer_date.notna() & item_enriched.order_estimated_delivery_date.notna()
    item_enriched["late_item"] = item_enriched.delivered_item & \
        (item_enriched.order_delivered_customer_date > item_enriched.order_estimated_delivery_date)

    # ---- order grain: delivery and review metrics
    om = eligible.copy()
    om["month"] = om.order_purchase_timestamp.dt.to_period("M").dt.to_timestamp()
    om["is_delivered"] = om.order_status.eq("delivered") & om.order_delivered_customer_date.notna() & \
        om.order_estimated_delivery_date.notna()
    om["days_late"] = (om.order_delivered_customer_date - om.order_estimated_delivery_date).dt.total_seconds() / 86400
    om["late_delivery"] = om.is_delivered & (om.days_late > 0)
    rev = d["reviews"].copy()
    rev["review_score"] = pd.to_numeric(rev.review_score, errors="coerce")
    rev_order = rev.groupby("order_id", as_index=False).review_score.mean()
    om = om.merge(rev_order, on="order_id", how="left")

    monthly_items = item_enriched.groupby("month", as_index=False).agg(
        gms_brl=("price", "sum"), item_count=("order_item_id", "count"), freight_brl=("freight_value", "sum"))
    monthly_orders = om.groupby("month", as_index=False).agg(
        orders=("order_id", "nunique"), delivered_orders=("is_delivered", "sum"),
        late_orders=("late_delivery", "sum"), review_score=("review_score", "mean"))
    monthly = monthly_items.merge(monthly_orders, on="month", how="outer").fillna(
        {"gms_brl": 0, "item_count": 0, "freight_brl": 0, "orders": 0, "delivered_orders": 0, "late_orders": 0})
    monthly["aov_brl"] = np.where(monthly.orders > 0, monthly.gms_brl / monthly.orders, np.nan)
    monthly["late_delivery_rate"] = np.where(monthly.delivered_orders > 0,
                                             monthly.late_orders / monthly.delivered_orders, np.nan)
    monthly = monthly.sort_values("month")

    category = item_enriched.groupby("category", as_index=False).agg(
        gms_brl=("price", "sum"), items=("order_item_id", "count"), sellers=("seller_id", "nunique")
    ).sort_values("gms_brl", ascending=False)
    category["gms_share"] = category.gms_brl / category.gms_brl.sum()
    category_monthly = item_enriched.groupby(["month", "category"], as_index=False).agg(
        gms_brl=("price", "sum"), items=("order_item_id", "count"))

    region = item_enriched.groupby("customer_state", as_index=False).agg(
        gms_brl=("price", "sum"), items=("order_item_id", "count"), sellers=("seller_id", "nunique")
    ).rename(columns={"customer_state": "state"}).sort_values("gms_brl", ascending=False)
    region["gms_share"] = region.gms_brl / region.gms_brl.sum()
    region_monthly = item_enriched.groupby(["month", "customer_state"], as_index=False).agg(
        gms_brl=("price", "sum"), items=("order_item_id", "count")).rename(columns={"customer_state": "state"})

    # ---- seller scorecard: monthly GMS target, late rate on delivered items only
    seller = item_enriched.groupby("seller_id", as_index=False).agg(
        gms_brl=("price", "sum"), items=("order_item_id", "count"), months_active=("month", "nunique"),
        delivered_items=("delivered_item", "sum"), late_items=("late_item", "sum"))
    seller["late_delivery_rate"] = seller.late_items / seller.delivered_items.replace(0, np.nan)
    seller = seller.merge(d["sellers"][["seller_id", "seller_state"]], on="seller_id", how="left")
    s_rev = item_enriched[["seller_id", "order_id"]].drop_duplicates().merge(
        rev_order, on="order_id", how="left").groupby("seller_id", as_index=False).review_score.mean()
    seller = seller.merge(s_rev, on="seller_id", how="left")
    monthly_target = float(CFG["seller_monthly_gms_target_brl"])
    seller["avg_monthly_gms_brl"] = seller.gms_brl / seller.months_active
    seller["target_monthly_gms_brl"] = monthly_target
    seller["attainment_pct"] = seller.avg_monthly_gms_brl / monthly_target
    fail_gms = seller.attainment_pct < 1
    fail_late = seller.late_delivery_rate > CFG["seller_late_delivery_rate_max"]   # NaN -> not failed
    fail_rev = seller.review_score < CFG["seller_review_score_min"]                # NaN -> not failed
    seller["criteria_failed"] = fail_gms.astype(int) + fail_late.astype(int) + fail_rev.astype(int)
    seller["rag_status"] = np.select([seller.criteria_failed == 0, seller.criteria_failed == 1],
                                     ["GREEN", "AMBER"], default="RED")
    seller = seller.sort_values("gms_brl", ascending=False)

    # ---- delivery performance vs reviews (business question 3)
    dr = om[om.is_delivered & om.review_score.notna()].copy()
    dr["delivery_bucket"] = pd.cut(dr.days_late, bins=[-np.inf, 0, 3, 7, np.inf],
                                   labels=["On time / early", "1-3 days late", "4-7 days late", "8+ days late"])
    delivery_reviews = dr.groupby("delivery_bucket", observed=True).agg(
        orders=("order_id", "nunique"), avg_review_score=("review_score", "mean"),
        pct_1_2_star=("review_score", lambda s: float((s <= 2).mean()))).reset_index()
    delivery_reviews["share_of_orders"] = delivery_reviews.orders / delivery_reviews.orders.sum()
    return dict(monthly=monthly, category=category, category_monthly=category_monthly, region=region,
                region_monthly=region_monthly, seller=seller, delivery_reviews=delivery_reviews,
                item_enriched=item_enriched)


def build_forecast(item_enriched):
    """Total + category forecasts. Method chosen by rolling-origin backtest on the total series."""
    h = int(CFG["forecast_months"])
    total = item_enriched.groupby("month").price.sum().reindex(WINDOW_MONTHS).fillna(0)
    summary, detail = fc.backtest(total)
    method = fc.best_method(summary)
    rows = []
    pred = fc.forecast_series(total, h, method)
    for dt, v in pred.items():
        rows.append({"category": "TOTAL", "month": dt, "forecast_gms_brl": float(v), "method": method})
    for cat, g in item_enriched.groupby("category"):
        s = g.groupby("month").price.sum().reindex(WINDOW_MONTHS).fillna(0)
        if (s > 0).sum() >= 12:
            p, m = fc.forecast_series(s, h, method), method
        else:
            p, m = fc.forecast_series(s, h, "3-month moving average"), "3-month moving average (sparse category)"
        for dt, v in p.items():
            rows.append({"category": cat, "month": dt, "forecast_gms_brl": float(v), "method": m})
    return pd.DataFrame(rows), summary, detail, method


def write_reports(m, quality, forecast_df, backtest_summary):
    monthly, category, region, seller = m["monthly"], m["category"], m["region"], m["seller"]
    tables = {"Monthly KPIs": monthly, "Category KPIs": category, "Region KPIs": region,
              "Seller Scorecard": seller, "Delivery vs Reviews": m["delivery_reviews"],
              "Data Quality": quality, "GMS Forecast": forecast_df, "Forecast Backtest": backtest_summary}
    with pd.ExcelWriter(OUT / "executive_report.xlsx", engine="openpyxl") as writer:
        for name, df in tables.items():
            df.to_excel(writer, sheet_name=name, index=False)
            ws = writer.sheets[name]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for col in ws.columns:
                width = min(max(max(len(str(c.value or "")) for c in col) + 2, 12), 34)
                ws.column_dimensions[col[0].column_letter].width = width

    from pptx import Presentation
    from pptx.util import Inches, Pt
    prs = Presentation()

    def slide(title, bullets):
        s = prs.slides.add_slide(prs.slide_layouts[5])
        s.shapes.title.text = title
        tf = s.shapes.add_textbox(Inches(.8), Inches(1.5), Inches(8.5), Inches(5.2)).text_frame
        tf.word_wrap = True
        for i, b in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = str(b); p.font.size = Pt(20); p.space_after = Pt(12)

    total = float(monthly.gms_brl.sum()); orders = int(monthly.orders.sum())
    late = float(monthly.late_orders.sum() / monthly.delivered_orders.sum()) if monthly.delivered_orders.sum() else 0
    period = f"{monthly.month.min():%b %Y} - {monthly.month.max():%b %Y}" if not monthly.empty else "No data"
    slide("E-commerce Performance | Executive Review",
          [f"Reporting period: {period} (complete months only)", "Source: Olist Brazilian E-Commerce Public Dataset",
           "All figures are calculated from the locally supplied source CSVs."])
    slide("Executive KPI Snapshot", [f"GMS: R$ {total:,.0f}", f"Eligible orders: {orders:,}",
                                     f"AOV: R$ {total / orders if orders else 0:,.2f}", f"Late delivery rate: {late:.1%}"])
    slide("Category Performance", [f"{r.category}: R$ {r.gms_brl:,.0f} ({r.gms_share:.1%})" for r in category.head(5).itertuples()])
    slide("Regional Performance", [f"{r.state}: R$ {r.gms_brl:,.0f} ({r.gms_share:.1%})" for r in region.head(5).itertuples()])
    dr = m["delivery_reviews"]
    slide("Delivery Performance vs Reviews",
          [f"{r.delivery_bucket}: avg review {r.avg_review_score:.2f} ({r.share_of_orders:.1%} of orders)" for r in dr.itertuples()])
    cnt = seller.rag_status.value_counts()
    slide("Seller Scorecard", [f"Green: {cnt.get('GREEN', 0)} | Amber: {cnt.get('AMBER', 0)} | Red: {cnt.get('RED', 0)}",
          f"Targets: R$ {CFG['seller_monthly_gms_target_brl']:,.0f} avg monthly GMS, late <= {CFG['seller_late_delivery_rate_max']:.0%}, review >= {CFG['seller_review_score_min']}",
          "Targets are configurable planning assumptions, not Olist data."])
    tot = forecast_df[forecast_df.category == "TOTAL"].sort_values("month")
    best = backtest_summary.iloc[0] if len(backtest_summary) else None
    slide("GMS Forecast", [f"{r.month:%b %Y}: R$ {r.forecast_gms_brl:,.0f}" for r in tot.itertuples()] +
          ([f"Method: {best.method} (backtest WAPE {best.WAPE_pct:.1f}%)"] if best is not None else []) +
          ["Historical 2017-18 data: a workflow demonstration, not a current forecast."])
    prs.save(OUT / "executive_summary.pptx")


def main():
    d = load_data()
    quality = quality_checks(d)
    m = build_marts(d)
    forecast_df, bt_summary, bt_detail, method = build_forecast(m["item_enriched"])
    outputs = {"gold_monthly_kpis": m["monthly"], "gold_category_kpis": m["category"],
               "gold_category_monthly_kpis": m["category_monthly"], "gold_region_kpis": m["region"],
               "gold_region_monthly_kpis": m["region_monthly"], "gold_seller_scorecard": m["seller"],
               "gold_delivery_vs_reviews": m["delivery_reviews"], "data_quality_report": quality,
               "monthly_gms_forecast": forecast_df, "forecast_backtest_summary": bt_summary,
               "forecast_backtest_detail": bt_detail}
    for name, df in outputs.items():
        df.to_csv(OUT / f"{name}.csv", index=False)
    write_reports(m, quality, forecast_df, bt_summary)
    summary = {"status": "SUCCESS", "window": f"{CFG['analysis_start_month']}..{CFG['analysis_end_month']}",
               "source_rows": {k: int(len(v)) for k, v in d.items()},
               "quality_passed": int((quality.status == "PASS").sum()),
               "quality_failed": int((quality.status == "FAIL").sum()),
               "gms_brl": float(m["monthly"].gms_brl.sum()), "orders": int(m["monthly"].orders.sum()),
               "forecast_method": method}
    (OUT / "pipeline_run.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print("\nBacktest (rolling origin):\n", bt_summary.round(2).to_string(index=False))
    if (quality.status == "FAIL").any():
        print("WARNING: data-quality checks failed; inspect outputs/data_quality_report.csv")


if __name__ == "__main__":
    main()
