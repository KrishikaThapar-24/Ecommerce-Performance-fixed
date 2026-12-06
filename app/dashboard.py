from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
st.set_page_config(page_title="Olist Performance Intelligence", layout="wide")
st.title("E-commerce Performance Intelligence")
st.caption("Olist Brazilian E-Commerce | complete months only | GMS = sum of item price (excl. freight)")

FILES = ["gold_monthly_kpis", "gold_category_monthly_kpis", "gold_region_monthly_kpis", "gold_seller_scorecard",
         "gold_delivery_vs_reviews", "data_quality_report", "monthly_gms_forecast", "forecast_backtest_summary"]
if [f for f in FILES if not (OUT / f"{f}.csv").exists()]:
    st.warning("Run `python scripts/run_pipeline.py` after adding the Olist CSV files to data/raw/.")
    st.stop()
monthly, cat_m, reg_m, seller, deliv, quality, forecast, backtest = [pd.read_csv(OUT / f"{f}.csv") for f in FILES]
for df in (monthly, cat_m, reg_m, forecast):
    df["month"] = pd.to_datetime(df.month)

st.sidebar.header("Filters")
months = sorted(monthly.month.dt.to_pydatetime())
lo, hi = st.sidebar.select_slider("Month range", options=months, value=(months[0], months[-1]),
                                  format_func=lambda d: d.strftime("%b %Y"))
cats = st.sidebar.multiselect("Category", sorted(cat_m.category.unique()))
states = st.sidebar.multiselect("Customer state", sorted(reg_m.state.unique()))
in_rng = lambda df: df[(df.month >= lo) & (df.month <= hi)]
monthly_f, cat_f, reg_f = in_rng(monthly), in_rng(cat_m), in_rng(reg_m)
if cats: cat_f = cat_f[cat_f.category.isin(cats)]
if states: reg_f = reg_f[reg_f.state.isin(states)]

c1, c2, c3, c4, c5 = st.columns(5)
gms, orders = monthly_f.gms_brl.sum(), monthly_f.orders.sum()
deliv_n, late_n = monthly_f.delivered_orders.sum(), monthly_f.late_orders.sum()
c1.metric("GMS", f"R$ {gms:,.0f}")
c2.metric("Orders", f"{orders:,.0f}")
c3.metric("AOV", f"R$ {gms / orders:,.2f}" if orders else "-")
c4.metric("Late delivery", f"{late_n / deliv_n:.1%}" if deliv_n else "-")
c5.metric("Avg review", f"{monthly_f.review_score.mean():.2f}")
st.caption("KPI cards follow the month range; category and state filters apply to the breakdown charts below.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Trend", "Category & region", "Delivery vs reviews", "Sellers", "Forecast & data health"])
with tab1:
    st.plotly_chart(px.line(monthly_f, x="month", y="gms_brl", markers=True, title="Monthly GMS (BRL)"), width="stretch")
    st.plotly_chart(px.line(monthly_f, x="month", y="late_delivery_rate", markers=True, title="Late delivery rate"), width="stretch")
with tab2:
    a, b = st.columns(2)
    top_c = cat_f.groupby("category", as_index=False).gms_brl.sum().nlargest(12, "gms_brl")
    top_r = reg_f.groupby("state", as_index=False).gms_brl.sum().nlargest(12, "gms_brl")
    a.plotly_chart(px.bar(top_c, x="gms_brl", y="category", orientation="h", title="Top categories").update_yaxes(autorange="reversed"), width="stretch")
    b.plotly_chart(px.bar(top_r, x="state", y="gms_brl", title="Top states"), width="stretch")
with tab3:
    st.write("Average review score by delivery performance (delivered orders with a review).")
    st.plotly_chart(px.bar(deliv, x="delivery_bucket", y="avg_review_score", text_auto=".2f"), width="stretch")
    st.dataframe(deliv, width="stretch")
with tab4:
    rag = st.multiselect("RAG status", ["GREEN", "AMBER", "RED"], default=["GREEN", "AMBER", "RED"])
    st.write(seller.rag_status.value_counts().to_dict())
    cols = ["seller_id", "seller_state", "gms_brl", "avg_monthly_gms_brl", "target_monthly_gms_brl", "attainment_pct",
            "late_delivery_rate", "review_score", "criteria_failed", "rag_status"]
    st.dataframe(seller[seller.rag_status.isin(rag)][cols], width="stretch")
with tab5:
    tot = forecast[forecast.category == "TOTAL"]
    hist = monthly[["month", "gms_brl"]].rename(columns={"gms_brl": "value"}).assign(kind="Actual")
    fut = tot[["month", "forecast_gms_brl"]].rename(columns={"forecast_gms_brl": "value"}).assign(kind="Forecast")
    st.plotly_chart(px.line(pd.concat([hist, fut]), x="month", y="value", color="kind", markers=True, title="Total GMS: actual and forecast"), width="stretch")
    st.caption(f"Method: {tot.method.iloc[0]}. Rolling-origin backtest below (lower WAPE is better).")
    st.dataframe(backtest, width="stretch")
    st.subheader("Data health")
    st.dataframe(quality, width="stretch")
