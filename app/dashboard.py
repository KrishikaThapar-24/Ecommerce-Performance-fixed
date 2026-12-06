from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
st.set_page_config(page_title="Olist | Executive Performance", page_icon="📊", layout="wide")

NAVY, BLUE, INK = "#0F172A", "#2563EB", "#172033"
MUTED, CANVAS, BORDER = "#64748B", "#F4F6FA", "#E2E8F0"
GREEN, AMBER, RED = "#15803D", "#D97706", "#B91C1C"
PALETTE = [BLUE, "#0F766E", AMBER, "#7C3AED", "#64748B", "#06B6D4"]

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, label, p {{ font-family:'DM Sans',sans-serif; }}
.stApp {{ background:{CANVAS}; color:{INK}; }}
/* tighten the page: no big empty band on top, wide centred content */
[data-testid="stHeader"] {{ background:transparent; height:2.2rem; }}
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer {{ visibility:hidden; height:0; }}
.block-container {{ padding:2.4rem 2.6rem 2rem 2.6rem; max-width:1680px; }}
[data-testid="stVerticalBlock"] {{ gap:1rem; }}

/* sidebar */
[data-testid="stSidebar"] {{ background:{NAVY}; border-right:1px solid #26334B; min-width:300px; }}
[data-testid="stSidebar"] .block-container, [data-testid="stSidebarUserContent"] {{ padding-top:1.4rem; }}
[data-testid="stSidebar"] * {{ color:#E2E8F0; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label {{ padding:9px 10px; border-radius:8px; font-size:16px; }}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{ background:#1E293B; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ color:#93C5FD !important; font-size:12px; font-weight:700; letter-spacing:.12em; text-transform:uppercase; }}
.brand-kicker {{ color:#93C5FD; font-size:12px; font-weight:700; letter-spacing:.16em; text-transform:uppercase; }}
.brand-title {{ font-family:Manrope,sans-serif; color:#fff !important; font-size:28px; font-weight:800; line-height:1.15; margin-top:8px; }}
.brand-sub, .side-foot {{ color:#94A3B8 !important; font-size:13px; line-height:1.65; margin-top:10px; }}
.side-divider {{ border-top:1px solid #334155; margin:20px 0 16px; }}

/* typography */
.eyebrow {{ color:{BLUE}; text-transform:uppercase; letter-spacing:.14em; font-size:13px; font-weight:700; margin:0 0 6px; }}
.page-title {{ color:{NAVY}; font-family:Manrope,sans-serif; font-size:42px; font-weight:800; letter-spacing:-.03em; line-height:1.1; }}
.page-subtitle {{ color:{MUTED}; font-size:17px; margin:10px 0 6px; line-height:1.5; }}
.section-title {{ color:{NAVY}; font-family:Manrope,sans-serif; font-size:21px; font-weight:700; margin:0 0 2px; letter-spacing:-.01em; }}
.section-sub {{ color:{MUTED}; font-size:14px; margin:0 0 4px; }}
[data-testid="stWidgetLabel"] p {{ color:{INK}; font-size:15px; font-weight:600; }}

/* KPI cards */
.kpi {{ background:#fff; border:1px solid {BORDER}; border-radius:14px; padding:20px 22px; min-height:132px; box-shadow:0 2px 10px rgba(15,23,42,.04); border-top:4px solid {BLUE}; }}
.kpi-label {{ color:{MUTED}; font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:.07em; }}
.kpi-value {{ color:{NAVY}; font-family:Manrope,sans-serif; font-size:30px; font-weight:800; margin-top:10px; white-space:nowrap; letter-spacing:-.03em; line-height:1.1; }}
.kpi-value.small {{ font-size:24px; padding-top:6px; }}
.kpi-note {{ color:{MUTED}; font-size:13px; margin-top:9px; }}
.kpi-note.up {{ color:{GREEN}; font-weight:600; }} .kpi-note.down {{ color:{RED}; font-weight:600; }}

/* chart / content cards (st.container(border=True)) */
[data-testid="stVerticalBlockBorderWrapper"] {{ background:#fff; border:1px solid {BORDER} !important; border-radius:14px; box-shadow:0 2px 10px rgba(15,23,42,.04); padding:6px 10px 2px; }}
.insight {{ border-left:4px solid {BLUE}; background:#EFF6FF; border-radius:0 10px 10px 0; padding:16px 18px; color:#1E3A8A; font-size:16px; line-height:1.6; }}
.fact {{ display:flex; justify-content:space-between; align-items:baseline; padding:12px 0; border-bottom:1px solid {BORDER}; font-size:16px; }}
.fact:last-child {{ border-bottom:none; }} .fact span {{ color:{MUTED}; }} .fact b {{ color:{NAVY}; font-family:Manrope,sans-serif; font-size:18px; }}
.footnote {{ color:{MUTED}; font-size:13px; line-height:1.55; margin-top:6px; }}
div[data-testid="stDataFrame"] {{ border:1px solid {BORDER}; border-radius:10px; }}
</style>
""", unsafe_allow_html=True)

FILES = {
    "monthly": "gold_monthly_kpis", "category": "gold_category_monthly_kpis",
    "region": "gold_region_monthly_kpis", "seller": "gold_seller_scorecard",
    "delivery": "gold_delivery_vs_reviews", "quality": "data_quality_report",
    "forecast": "monthly_gms_forecast", "backtest": "forecast_backtest_summary",
}
missing = [v for v in FILES.values() if not (OUT / f"{v}.csv").exists()]
if missing:
    st.error("Gold outputs are missing. Run `python scripts/run_pipeline.py` from the project root.")
    st.code("\n".join(f"outputs/{x}.csv" for x in missing))
    st.stop()

D = {k: pd.read_csv(OUT / f"{v}.csv") for k, v in FILES.items()}
for k in ("monthly", "category", "region", "forecast"):
    D[k]["month"] = pd.to_datetime(D[k]["month"], errors="coerce")
monthly = D["monthly"].dropna(subset=["month"]).sort_values("month")
if monthly.empty:
    st.error("No valid monthly KPI records were found.")
    st.stop()


def stretch(fn, *a, **k):
    """width='stretch' on new Streamlit, use_container_width on older versions."""
    try:
        return fn(*a, width="stretch", **k)
    except TypeError:
        return fn(*a, use_container_width=True, **k)


def money(v, d=0):
    return f"R$ {v:,.{d}f}"


def kpi(label, value, note, tone="", small=False):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div>'
                f'<div class="kpi-value{" small" if small else ""}">{value}</div>'
                f'<div class="kpi-note {tone}">{note}</div></div>', unsafe_allow_html=True)


def header(kicker, title, subtitle):
    st.markdown(f'<div class="eyebrow">{kicker}</div><div class="page-title">{title}</div>'
                f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def style_fig(fig, height):
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="DM Sans", color=INK, size=14), margin=dict(l=4, r=12, t=14, b=4),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=13), title=None),
                      hoverlabel=dict(bgcolor=NAVY, font_color="#fff", font_size=13))
    fig.update_xaxes(showgrid=False, linecolor=BORDER, tickfont=dict(color=MUTED, size=13), title=None)
    fig.update_yaxes(showgrid=True, gridcolor="#EEF2F7", zeroline=False, tickfont=dict(color=MUTED, size=13), title=None)
    return fig


def card(title, fig, height=340, sub=None):
    """Title + chart together inside one bordered white card."""
    with st.container(border=True):
        st.markdown(f'<div class="section-title">{title}</div>' + (f'<div class="section-sub">{sub}</div>' if sub else ""),
                    unsafe_allow_html=True)
        stretch(st.plotly_chart, style_fig(fig, height), config={"displayModeBar": False})


def table(df, **k):
    stretch(st.dataframe, df, hide_index=True, **k)


with st.sidebar:
    st.markdown('<div class="brand-kicker">Business intelligence</div><div class="brand-title">Olist Executive<br>Performance</div>'
                '<div class="brand-sub">E-commerce reporting &amp; forecasting<br>Brazil · Historical dataset</div><div class="side-divider"></div>',
                unsafe_allow_html=True)
    page = st.radio("Workspace", ["Executive overview", "Category & region", "Delivery vs reviews", "Seller scorecard", "Forecast & data health"])
    st.markdown('<div class="side-divider"></div>', unsafe_allow_html=True)
    opts = monthly.month.dt.to_pydatetime().tolist()
    period = st.select_slider("Reporting period", options=opts, value=(opts[0], opts[-1]), format_func=lambda x: x.strftime("%b %Y"))
    st.markdown('<div class="side-divider"></div><div class="side-foot"><b>SOURCE</b><br>Olist Brazilian E-Commerce Public Dataset<br><br>'
                'GMS = item price excluding freight.<br>Reporting window: Jan 2017 – Aug 2018.</div>', unsafe_allow_html=True)

lo, hi = pd.Timestamp(period[0]), pd.Timestamp(period[1])
mf = monthly[(monthly.month >= lo) & (monthly.month <= hi)].copy()
cf = D["category"][(D["category"].month >= lo) & (D["category"].month <= hi)].copy()
rf = D["region"][(D["region"].month >= lo) & (D["region"].month <= hi)].copy()

if page == "Executive overview":
    header("Executive reporting", "Performance at a glance", "Merchandise sales, order activity and customer experience for the selected period.")
    gms = float(mf.gms_brl.sum()); orders = int(mf.orders.sum()); delivered = float(mf.delivered_orders.sum()); late = float(mf.late_orders.sum())
    rv = mf.dropna(subset=["review_score"])
    review = float((rv.review_score * rv.orders).sum() / rv.orders.sum()) if len(rv) and rv.orders.sum() else float("nan")
    note, tone = "Item price · freight excluded", ""
    if len(mf) > 1 and float(mf.iloc[-2].gms_brl):
        ch = float(mf.iloc[-1].gms_brl) / float(mf.iloc[-2].gms_brl) - 1
        note, tone = f"{'▲' if ch >= 0 else '▼'} {abs(ch):.1%} vs prior month", ("up" if ch >= 0 else "down")
    cols = st.columns(5, gap="medium")
    vals = [("Total GMS", money(gms), note, tone), ("Eligible orders", f"{orders:,}", "Distinct eligible orders", ""),
            ("Average order value", money(gms / orders, 2) if orders else "—", "GMS ÷ eligible orders", ""),
            ("Late delivery rate", f"{late / delivered:.1%}" if delivered else "—", "Delivered orders with dates", ""),
            ("Average review", f"{review:.2f} / 5" if pd.notna(review) else "—", "Order-level review average", "")]
    for c, (a, b, d, t) in zip(cols, vals):
        with c: kpi(a, b, d, t)
    left, right = st.columns([1.9, 1], gap="medium")
    with left:
        fig = go.Figure()
        fig.add_bar(x=mf.month, y=mf.gms_brl, name="GMS (BRL)", marker_color=BLUE, opacity=.92)
        fig.add_scatter(x=mf.month, y=mf.orders, name="Orders", mode="lines+markers", yaxis="y2",
                        line=dict(color=AMBER, width=3), marker=dict(size=7))
        fig.update_layout(yaxis=dict(tickprefix="R$ ", tickformat=".2s"), yaxis2=dict(overlaying="y", side="right", showgrid=False, tickformat=",.0f", tickfont=dict(color=MUTED, size=13)))
        card("Monthly merchandise sales", fig, 400, "GMS (bars) and order volume (line)")
    with right:
        reg = rf.groupby("state", as_index=False).gms_brl.sum().nlargest(6, "gms_brl")
        fig = px.pie(reg, names="state", values="gms_brl", hole=.6, color_discrete_sequence=[NAVY, BLUE, "#60A5FA", "#93C5FD", "#CBD5E1", "#64748B"])
        fig.update_traces(textposition="inside", textinfo="percent", textfont_size=14, textfont_color="#fff", sort=False)
        fig.update_layout(showlegend=True, legend=dict(orientation="v", yanchor="middle", y=.5, xanchor="left", x=1.0, font=dict(size=14)))
        card("Regional contribution", fig, 400, "Top 6 customer states by GMS")
    left, right = st.columns([1.9, 1], gap="medium")
    with left:
        fig = px.line(mf, x="month", y="late_delivery_rate", markers=True)
        fig.update_traces(line=dict(color=AMBER, width=3), marker=dict(size=8)); fig.update_yaxes(tickformat=".0%")
        card("Late delivery trend", fig, 300, "Share of delivered orders arriving after the estimated date")
    with right:
        topc = cf.groupby("category", as_index=False).gms_brl.sum().sort_values("gms_brl", ascending=False)
        topr = rf.groupby("state", as_index=False).gms_brl.sum().sort_values("gms_brl", ascending=False)
        with st.container(border=True):
            st.markdown('<div class="section-title">Executive readout</div>', unsafe_allow_html=True)
            if len(mf) > 1 and float(mf.iloc[0].gms_brl):
                chg = float(mf.iloc[-1].gms_brl) / float(mf.iloc[0].gms_brl) - 1
                msg = f"Monthly GMS {'grew' if chg >= 0 else 'fell'} <b>{abs(chg):.0%}</b> from {mf.iloc[0].month:%b %Y} to {mf.iloc[-1].month:%b %Y}."
            else:
                msg = "Select a wider reporting period to compare monthly performance."
            st.markdown(f'<div class="insight">{msg}</div>', unsafe_allow_html=True)
            top_share = topc.iloc[0].gms_brl / topc.gms_brl.sum() if len(topc) else 0
            st.markdown(f'<div class="fact"><span>Leading category</span><b>{topc.iloc[0].category if len(topc) else "—"} ({top_share:.0%})</b></div>'
                        f'<div class="fact"><span>Leading customer state</span><b>{topr.iloc[0].state if len(topr) else "—"}</b></div>'
                        f'<div class="fact"><span>Months in view</span><b>{len(mf)}</b></div>', unsafe_allow_html=True)
    

elif page == "Category & region":
    header("Commercial performance", "Category & regional mix", "Where merchandise sales are concentrated across products and customer markets.")
    a, b = st.columns(2, gap="medium")
    with a: cats = st.multiselect("Focus categories", sorted(cf.category.dropna().unique()), placeholder="All categories")
    with b: states = st.multiselect("Focus customer states", sorted(rf.state.dropna().unique()), placeholder="All states")
    cdata = cf[cf.category.isin(cats)] if cats else cf
    rdata = rf[rf.state.isin(states)] if states else rf
    left, right = st.columns(2, gap="medium")
    with left:
        top = cdata.groupby("category", as_index=False).gms_brl.sum().nlargest(10, "gms_brl").sort_values("gms_brl")
        fig = px.bar(top, x="gms_brl", y="category", orientation="h", text_auto=".2s", color_discrete_sequence=[BLUE])
        fig.update_traces(textposition="outside", cliponaxis=False, textfont_size=13); fig.update_xaxes(tickprefix="R$ ", tickformat=".2s")
        card("Top product categories", fig, 420, "Top 10 by GMS")
    with right:
        top = rdata.groupby("state", as_index=False).gms_brl.sum().nlargest(10, "gms_brl").sort_values("gms_brl")
        fig = px.bar(top, x="gms_brl", y="state", orientation="h", text_auto=".2s", color_discrete_sequence=["#475569"])
        fig.update_traces(textposition="outside", cliponaxis=False, textfont_size=13); fig.update_xaxes(tickprefix="R$ ", tickformat=".2s")
        card("Top customer states", fig, 420, "Top 10 by GMS")
    if not cdata.empty:
        topcats = cdata.groupby("category").gms_brl.sum().nlargest(6).index
        trend = cdata[cdata.category.isin(topcats)].groupby(["month", "category"], as_index=False).gms_brl.sum()
        fig = px.line(trend, x="month", y="gms_brl", color="category", markers=True, color_discrete_sequence=PALETTE)
        fig.update_yaxes(tickprefix="R$ ", tickformat=".2s")
        card("Category contribution over time", fig, 340, "Top 6 categories in the selected view")
    st.markdown('<div class="footnote">State refers to the customer delivery state. GMS is based on item price and excludes freight.</div>', unsafe_allow_html=True)

elif page == "Delivery vs reviews":
    header("Customer experience", "Delivery performance & reviews", "How delivery timing relates to customer review scores.")
    dr = D["delivery"].copy()
    on = dr[dr.delivery_bucket == "On time / early"]; late8 = dr[dr.delivery_bucket == "8+ days late"]
    onscore = float(on.avg_review_score.iloc[0]) if len(on) else float("nan")
    latescore = float(late8.avg_review_score.iloc[0]) if len(late8) else float("nan")
    diff = onscore - latescore if pd.notna(onscore) and pd.notna(latescore) else float("nan")
    late_rate = float(mf.late_orders.sum() / mf.delivered_orders.sum()) if mf.delivered_orders.sum() else float("nan")
    cols = st.columns(4, gap="medium")
    vals = [("Review · on time / early", f"{onscore:.2f}" if pd.notna(onscore) else "—", "Average review score"),
            ("Review · 8+ days late", f"{latescore:.2f}" if pd.notna(latescore) else "—", "Average review score"),
            ("Review score gap", f"{diff:.2f}" if pd.notna(diff) else "—", "On-time minus 8+ days late"),
            ("Late delivery rate", f"{late_rate:.1%}" if pd.notna(late_rate) else "—", "Selected reporting period")]
    for c, (a, b, d) in zip(cols, vals):
        with c: kpi(a, b, d)
    order = ["On time / early", "1-3 days late", "4-7 days late", "8+ days late"]
    dr["delivery_bucket"] = pd.Categorical(dr.delivery_bucket, categories=order, ordered=True); dr = dr.sort_values("delivery_bucket")
    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        fig = px.bar(dr, x="delivery_bucket", y="avg_review_score", text_auto=".2f", color="avg_review_score", color_continuous_scale=["#D97706", "#93C5FD", BLUE])
        fig.update_coloraxes(showscale=False); fig.update_traces(textposition="outside", textfont_size=15); fig.update_yaxes(range=[0, 5.5])
        card("Average review by delivery bucket", fig, 360, "Delivered orders with a review")
    with right:
        fig = px.bar(dr, x="delivery_bucket", y="pct_1_2_star", text_auto=".1%", color_discrete_sequence=["#B91C1C"])
        fig.update_traces(textposition="outside", textfont_size=15, hovertemplate="%{x}<br>1–2 star share: %{y:.1%}<extra></extra>"); fig.update_yaxes(tickformat=".0%")
        card("Low-score review share", fig, 360, "Share of 1–2 star reviews")
    if pd.notna(diff):
        st.markdown(f'<div class="insight">Orders delivered 8+ days late scored <b>{diff:.2f} points lower</b> on average than orders delivered on time or early. This is an observed association, not proof of causation.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown('<div class="section-title">Detail by delivery bucket</div>', unsafe_allow_html=True)
        table(dr.astype({"delivery_bucket": "string"}))
    st.markdown('<div class="footnote">Review scores are averaged per order first. Includes delivered orders with a review and valid delivery dates.</div>', unsafe_allow_html=True)

elif page == "Seller scorecard":
    header("Partner performance", "Seller scorecard", "Seller contribution and performance against configurable planning thresholds.")
    s = D["seller"].copy(); s["seller_short"] = s.seller_id.astype(str).str[:8]
    a, b = st.columns([1, 2], gap="medium")
    with a: rag = st.multiselect("Performance status", ["GREEN", "AMBER", "RED"], default=["GREEN", "AMBER", "RED"])
    with b: states = st.multiselect("Seller state", sorted(s.seller_state.dropna().unique()), placeholder="All states")
    sf = s[s.rag_status.isin(rag)].copy()
    if states: sf = sf[sf.seller_state.isin(states)]
    counts = s.rag_status.value_counts(); att = float(s.attainment_pct.mean()) if len(s) else float("nan")
    cols = st.columns(5, gap="medium")
    vals = [("Sellers", f"{len(s):,}", "In analysis window"), ("Green", f"{counts.get('GREEN', 0):,}", "All criteria met"),
            ("Amber", f"{counts.get('AMBER', 0):,}", "One criterion missed"), ("Red", f"{counts.get('RED', 0):,}", "Two or more missed"),
            ("Avg. target attainment", f"{att:.1%}" if pd.notna(att) else "—", "Average seller attainment")]
    for c, (a_, b_, d_) in zip(cols, vals):
        with c: kpi(a_, b_, d_)
    left, right = st.columns([1, 1.7], gap="medium")
    cmap = {"GREEN": GREEN, "AMBER": AMBER, "RED": RED}
    with left:
        fig = px.pie(pd.DataFrame({"status": ["GREEN", "AMBER", "RED"], "count": [counts.get(x, 0) for x in cmap]}), names="status", values="count",
                     hole=.6, color="status", color_discrete_map=cmap)
        fig.update_traces(textinfo="value", textposition="inside", textfont_size=15, textfont_color="#fff", sort=False)
        fig.update_layout(showlegend=True, legend=dict(orientation="v", yanchor="middle", y=.5, xanchor="left", x=1.0, font=dict(size=14)))
        card("Seller status distribution", fig, 360, "All sellers")
    with right:
        fig = px.scatter(sf, x="late_delivery_rate", y="review_score", size="gms_brl", color="rag_status", hover_name="seller_short", color_discrete_map=cmap)
        fig.update_xaxes(tickformat=".0%", title="Late delivery rate"); fig.update_yaxes(range=[1, 5.2], title="Avg review score")
        card("Delivery and review performance", fig, 360, "Bubble size = seller GMS")
    with st.container(border=True):
        st.markdown('<div class="section-title">Seller detail</div>', unsafe_allow_html=True)
        cols_ = ["seller_short", "seller_state", "gms_brl", "avg_monthly_gms_brl", "target_monthly_gms_brl", "attainment_pct", "late_delivery_rate", "review_score", "criteria_failed", "rag_status"]
        styled = sf[cols_].sort_values("gms_brl", ascending=False).style.format({"gms_brl": "R$ {:,.0f}", "avg_monthly_gms_brl": "R$ {:,.0f}", "target_monthly_gms_brl": "R$ {:,.0f}", "attainment_pct": "{:.1%}", "late_delivery_rate": "{:.1%}", "review_score": "{:.2f}"})
        table(styled, height=420)
    st.markdown('<div class="footnote">GREEN = no criteria missed; AMBER = one; RED = two or more. Thresholds are planning assumptions in config/targets.json. Seller late rate uses delivered item lines.</div>', unsafe_allow_html=True)

elif page == "Forecast & data health":
    header("Planning & controls", "Forecast outlook & data health", "A backtested forecasting workflow alongside source-data quality checks.")
    f = D["forecast"].copy(); bt = D["backtest"].copy(); tot = f[f.category == "TOTAL"].sort_values("month")
    next3 = float(tot.forecast_gms_brl.sum()) if len(tot) else 0
    method = str(tot.method.iloc[0]) if len(tot) else "Not available"
    best = float(bt.WAPE_pct.min()) if len(bt) and "WAPE_pct" in bt else float("nan")
    q = D["quality"]; failed = int((q.status == "FAIL").sum()) if "status" in q else 0
    cols = st.columns(4, gap="medium")
    vals = [("Next 3 months forecast", money(next3), "Total forecast GMS", False), ("Selected method", method, "Chosen by rolling-origin WAPE", True),
            ("Best backtest WAPE", f"{best:.1f}%" if pd.notna(best) else "—", "Lower is better", False),
            ("Data quality", "All checks pass" if failed == 0 else f"{failed} failed", f"{len(q)} checks evaluated", True)]
    for c, (a, b, d, sm) in zip(cols, vals):
        with c: kpi(a, b, d, small=sm)
    left, right = st.columns([1.5, 1], gap="medium")
    with left:
        fig = go.Figure()
        fig.add_scatter(x=monthly.month, y=monthly.gms_brl, mode="lines+markers", name="Actual", line=dict(color=BLUE, width=3), marker=dict(size=7))
        fig.add_scatter(x=tot.month, y=tot.forecast_gms_brl, mode="lines+markers", name="Forecast", line=dict(color=AMBER, width=3, dash="dash"), marker=dict(size=8))
        fig.update_yaxes(tickprefix="R$ ", tickformat=".2s")
        card("Historical GMS and forecast", fig, 360, "Actuals through Aug 2018, then the 3-month forecast")
    with right:
        if len(bt):
            fig = px.bar(bt.sort_values("WAPE_pct", ascending=False), x="WAPE_pct", y="method", orientation="h", color_discrete_sequence=[BLUE])
            fig.update_traces(texttemplate="%{x:.1f}%", textposition="outside", textfont_size=14, cliponaxis=False); fig.update_xaxes(ticksuffix="%", range=[0, float(bt.WAPE_pct.max()) * 1.25])
            card("Rolling-origin model comparison", fig, 360, "Pooled WAPE across backtest origins (lower is better)")
        else:
            st.info("No backtest results are available.")
    l2, r2 = st.columns([1, 1.3], gap="medium")
    with l2:
        with st.container(border=True):
            st.markdown('<div class="section-title">Backtest summary</div>', unsafe_allow_html=True); table(bt)
    with r2:
        with st.container(border=True):
            st.markdown('<div class="section-title">Data quality checks</div>', unsafe_allow_html=True); table(q, height=360)
    st.markdown('<div class="footnote">Forecasts use historical 2017–2018 Olist data and demonstrate a modelling workflow, not a current marketplace outlook. Interpret category forecasts cautiously.</div>', unsafe_allow_html=True)