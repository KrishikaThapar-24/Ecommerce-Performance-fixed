from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
st.set_page_config(page_title="Olist | Executive Performance", page_icon="◼", layout="wide")

NAVY, BLUE, INK = "#0F172A", "#2563EB", "#172033"
MUTED, CANVAS, BORDER = "#64748B", "#F4F6FA", "#E5EAF1"
GREEN, AMBER, RED = "#15803D", "#D97706", "#B91C1C"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html,body,[class*="css"]{{font-family:'DM Sans',sans-serif;color:{INK}}}
.stApp{{background:{CANVAS}}}
[data-testid="stHeader"]{{background:rgba(244,246,250,.94)}}
[data-testid="stSidebar"]{{background:{NAVY};border-right:1px solid #26334B}}
[data-testid="stSidebar"] *{{color:#E2E8F0}}
[data-testid="stSidebar"] [data-testid="stRadio"] label{{padding:7px 9px}}
.brand-kicker{{color:#93C5FD;font-size:10px;font-weight:700;letter-spacing:.16em;text-transform:uppercase}}
.brand-title{{font-family:Manrope,sans-serif;color:#fff;font-size:23px;font-weight:800;line-height:1.15;margin-top:8px}}
.brand-sub,.side-foot{{color:#94A3B8;font-size:11px;line-height:1.6;margin-top:8px}}
.side-divider{{border-top:1px solid #334155;margin:19px 0 14px}}
.eyebrow{{color:{BLUE};text-transform:uppercase;letter-spacing:.13em;font-size:10px;font-weight:700;margin:3px 0 5px}}
.page-title{{color:{NAVY};font-family:Manrope,sans-serif;font-size:29px;font-weight:800;letter-spacing:-.035em;line-height:1.15}}
.page-subtitle{{color:{MUTED};font-size:12px;margin-top:7px;margin-bottom:18px}}
.section-title{{color:{NAVY};font-family:Manrope,sans-serif;font-size:15px;font-weight:700;margin:4px 0 10px}}
.kpi{{background:#fff;border:1px solid {BORDER};border-radius:12px;padding:15px 16px;min-height:108px;box-shadow:0 2px 8px rgba(15,23,42,.025)}}
.kpi-label{{color:{MUTED};font-size:10px;font-weight:700;text-transform:uppercase;letter-spacing:.08em}}
.kpi-value{{color:{NAVY};font-family:Manrope,sans-serif;font-size:24px;font-weight:800;margin-top:9px;letter-spacing:-.035em;line-height:1.1}}
.kpi-note{{color:{MUTED};font-size:10px;margin-top:7px}}
.panel{{background:#fff;border:1px solid {BORDER};border-radius:12px;padding:12px 14px 4px;box-shadow:0 2px 8px rgba(15,23,42,.025)}}
.insight{{border-left:3px solid {BLUE};background:#EFF6FF;border-radius:0 9px 9px 0;padding:12px 14px;color:#1E3A8A;font-size:12px;line-height:1.55}}
.footnote{{color:{MUTED};font-size:10px;line-height:1.5}}
div[data-testid="stDataFrame"]{{border:1px solid {BORDER};border-radius:10px}}
#MainMenu,footer{{visibility:hidden}}
</style>
""", unsafe_allow_html=True)

FILES = {
    "monthly":"gold_monthly_kpis", "category":"gold_category_monthly_kpis",
    "region":"gold_region_monthly_kpis", "seller":"gold_seller_scorecard",
    "delivery":"gold_delivery_vs_reviews", "quality":"data_quality_report",
    "forecast":"monthly_gms_forecast", "backtest":"forecast_backtest_summary",
}
missing = [v for v in FILES.values() if not (OUT / f"{v}.csv").exists()]
if missing:
    st.error("Gold outputs are missing. Run `python scripts/run_pipeline.py` from the project root.")
    st.code("\n".join(f"outputs/{x}.csv" for x in missing))
    st.stop()

D = {k:pd.read_csv(OUT / f"{v}.csv") for k,v in FILES.items()}
for k in ("monthly","category","region","forecast"):
    D[k]["month"] = pd.to_datetime(D[k]["month"], errors="coerce")
monthly = D["monthly"].dropna(subset=["month"]).sort_values("month")
if monthly.empty:
    st.error("No valid monthly KPI records were found.")
    st.stop()

def money(v, d=0): return f"R$ {v:,.{d}f}"
def kpi(label, value, note):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)
def header(kicker, title, subtitle):
    st.markdown(f'<div class="eyebrow">{kicker}</div><div class="page-title">{title}</div><div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)
def section(title): st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
def style_fig(fig, height=320):
    fig.update_layout(height=height,paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans",color=MUTED,size=11),margin=dict(l=8,r=12,t=25,b=8),
        legend=dict(orientation="h",yanchor="bottom",y=1.02,xanchor="right",x=1),
        hoverlabel=dict(bgcolor=NAVY,font_color="#fff"))
    fig.update_xaxes(showgrid=False,linecolor=BORDER,tickfont=dict(color=MUTED))
    fig.update_yaxes(showgrid=True,gridcolor="#EEF2F7",zeroline=False,tickfont=dict(color=MUTED))
    return fig
def chart(fig, height=320):
    st.markdown('<div class="panel">',unsafe_allow_html=True)
    st.plotly_chart(style_fig(fig,height),use_container_width=True,config={"displayModeBar":False})
    st.markdown("</div>",unsafe_allow_html=True)

with st.sidebar:
    st.markdown('<div style="padding:14px 5px 4px"><div class="brand-kicker">Business intelligence</div><div class="brand-title">Olist Executive<br>Performance</div><div class="brand-sub">E-commerce reporting & forecasting<br>Brazil · Historical dataset</div></div><div class="side-divider"></div>',unsafe_allow_html=True)
    page = st.radio("WORKSPACE",["Executive overview","Category & region","Delivery vs reviews","Seller scorecard","Forecast & data health"])
    st.markdown('<div class="side-divider"></div>',unsafe_allow_html=True)
    st.caption("REPORT FILTERS")
    opts = monthly.month.dt.to_pydatetime().tolist()
    period = st.select_slider("Reporting period",options=opts,value=(opts[0],opts[-1]),format_func=lambda x:x.strftime("%b %Y"))
    st.markdown('<div class="side-divider"></div><div class="side-foot">SOURCE<br>Olist Brazilian E-Commerce Public Dataset<br><br>GMS = item price excluding freight.<br>Reporting window: Jan 2017 – Aug 2018.</div>',unsafe_allow_html=True)

lo,hi = pd.Timestamp(period[0]),pd.Timestamp(period[1])
mf = monthly[(monthly.month>=lo)&(monthly.month<=hi)].copy()
cf = D["category"][(D["category"].month>=lo)&(D["category"].month<=hi)].copy()
rf = D["region"][(D["region"].month>=lo)&(D["region"].month<=hi)].copy()

if page == "Executive overview":
    header("Executive reporting","Performance at a glance","A consolidated view of merchandise sales, order activity and customer experience.")
    gms=float(mf.gms_brl.sum()); orders=int(mf.orders.sum()); delivered=float(mf.delivered_orders.sum()); late=float(mf.late_orders.sum())
    review=float(mf.review_score.mean()) if mf.review_score.notna().any() else float("nan")
    cols=st.columns(5,gap="small")
    vals=[("Gross merchandise sales",money(gms),"Item price · freight excluded"),("Eligible orders",f"{orders:,}","Distinct eligible orders"),("Average order value",money(gms/orders,2) if orders else "—","GMS ÷ eligible orders"),("Late delivery rate",f"{late/delivered:.1%}" if delivered else "—","Delivered orders with dates"),("Average review",f"{review:.2f}" if pd.notna(review) else "—","Order-level review average")]
    for c,(a,b,d) in zip(cols,vals):
        with c:kpi(a,b,d)
    st.write("")
    left,right=st.columns([1.65,1],gap="medium")
    with left:
        section("Monthly merchandise sales")
        fig=go.Figure()
        fig.add_bar(x=mf.month,y=mf.gms_brl,name="GMS",marker_color=BLUE,opacity=.9)
        fig.add_scatter(x=mf.month,y=mf.orders,name="Orders",mode="lines+markers",yaxis="y2",line=dict(color="#94A3B8",width=2),marker=dict(size=5))
        fig.update_layout(yaxis=dict(title="GMS (BRL)",tickprefix="R$ ",gridcolor="#EEF2F7"),yaxis2=dict(title="Orders",overlaying="y",side="right",showgrid=False))
        chart(fig,340)
    with right:
        section("Regional contribution")
        reg=rf.groupby("state",as_index=False).gms_brl.sum().nlargest(6,"gms_brl")
        fig=px.pie(reg,names="state",values="gms_brl",hole=.68,color_discrete_sequence=[NAVY,BLUE,"#60A5FA","#93C5FD","#CBD5E1","#64748B"])
        fig.update_traces(textposition="outside",textinfo="label+percent")
        chart(fig,340)
    left,right=st.columns(2,gap="medium")
    with left:
        section("Late delivery trend")
        fig=px.line(mf,x="month",y="late_delivery_rate",markers=True)
        fig.update_traces(line=dict(color=AMBER,width=2.5),marker=dict(size=6));fig.update_yaxes(tickformat=".0%")
        chart(fig,250)
    with right:
        section("Executive readout")
        if len(mf)>1 and float(mf.iloc[0].gms_brl):
            change=float(mf.iloc[-1].gms_brl)/float(mf.iloc[0].gms_brl)-1
            msg=f"Monthly GMS {'increased' if change>=0 else 'decreased'} by {abs(change):.1%} from {mf.iloc[0].month:%b %Y} to {mf.iloc[-1].month:%b %Y}. Interpret this alongside order volumes and historical dataset coverage."
        else: msg="Select a wider reporting period to compare monthly performance."
        st.markdown(f'<div class="insight">{msg}</div>',unsafe_allow_html=True)
        topc=cf.groupby("category",as_index=False).gms_brl.sum().sort_values("gms_brl",ascending=False)
        topr=rf.groupby("state",as_index=False).gms_brl.sum().sort_values("gms_brl",ascending=False)
        st.markdown(f"**Leading category**  \n{topc.iloc[0].category if len(topc) else '—'}")
        st.markdown(f"**Leading customer state**  \n{topr.iloc[0].state if len(topr) else '—'}")
    st.markdown('<div class="footnote">GMS is a merchandise-value proxy based on item price, excluding freight. Historical dataset coverage: 2016–2018; this report uses Jan 2017–Aug 2018.</div>',unsafe_allow_html=True)

elif page == "Category & region":
    header("Commercial performance","Category & regional mix","Understand where merchandise sales are concentrated across products and customer markets.")
    a,b=st.columns(2)
    with a: cats=st.multiselect("Focus categories",sorted(cf.category.dropna().unique()))
    with b: states=st.multiselect("Focus customer states",sorted(rf.state.dropna().unique()))
    cdata=cf[cf.category.isin(cats)] if cats else cf
    rdata=rf[rf.state.isin(states)] if states else rf
    left,right=st.columns(2,gap="medium")
    with left:
        section("Top product categories")
        top=cdata.groupby("category",as_index=False).gms_brl.sum().nlargest(10,"gms_brl").sort_values("gms_brl")
        fig=px.bar(top,x="gms_brl",y="category",orientation="h",text_auto=".2s",color_discrete_sequence=[BLUE])
        fig.update_traces(textposition="outside",cliponaxis=False);fig.update_xaxes(tickprefix="R$ ")
        chart(fig,390)
    with right:
        section("Top customer states")
        top=rdata.groupby("state",as_index=False).gms_brl.sum().nlargest(10,"gms_brl").sort_values("gms_brl")
        fig=px.bar(top,x="gms_brl",y="state",orientation="h",text_auto=".2s",color_discrete_sequence=["#64748B"])
        fig.update_traces(textposition="outside",cliponaxis=False);fig.update_xaxes(tickprefix="R$ ")
        chart(fig,390)
    section("Category contribution over time")
    if not cdata.empty:
        topcats=cdata.groupby("category").gms_brl.sum().nlargest(6).index
        trend=cdata[cdata.category.isin(topcats)].groupby(["month","category"],as_index=False).gms_brl.sum()
        fig=px.line(trend,x="month",y="gms_brl",color="category",markers=True,color_discrete_sequence=[NAVY,BLUE,"#60A5FA","#0F766E",AMBER,"#94A3B8"])
        fig.update_yaxes(tickprefix="R$ ");chart(fig,320)
    st.markdown('<div class="footnote">State refers to the customer delivery state. GMS is based on item price and excludes freight.</div>',unsafe_allow_html=True)

elif page == "Delivery vs reviews":
    header("Customer experience","Delivery performance & reviews","Explore the association between delivery timing and customer review scores.")
    dr=D["delivery"].copy(); on=dr[dr.delivery_bucket=="On time / early"]; late8=dr[dr.delivery_bucket=="8+ days late"]
    onscore=float(on.avg_review_score.iloc[0]) if len(on) else float("nan")
    latescore=float(late8.avg_review_score.iloc[0]) if len(late8) else float("nan")
    diff=onscore-latescore if pd.notna(onscore) and pd.notna(latescore) else float("nan")
    late_rate=float(mf.late_orders.sum()/mf.delivered_orders.sum()) if mf.delivered_orders.sum() else float("nan")
    cols=st.columns(4)
    vals=[("Review · on time / early",f"{onscore:.2f}" if pd.notna(onscore) else "—","Average review"),("Review · 8+ days late",f"{latescore:.2f}" if pd.notna(latescore) else "—","Average review"),("Review score difference",f"{diff:.2f}" if pd.notna(diff) else "—","On-time minus 8+ days late"),("Late delivery rate",f"{late_rate:.1%}" if pd.notna(late_rate) else "—","Selected reporting period")]
    for c,(a,b,d) in zip(cols,vals):
        with c:kpi(a,b,d)
    left,right=st.columns([1.2,1],gap="medium")
    order=["On time / early","1-3 days late","4-7 days late","8+ days late"]
    dr["delivery_bucket"]=pd.Categorical(dr.delivery_bucket,categories=order,ordered=True);dr=dr.sort_values("delivery_bucket")
    with left:
        section("Average review by delivery bucket")
        fig=px.bar(dr,x="delivery_bucket",y="avg_review_score",text_auto=".2f",color="avg_review_score",color_continuous_scale=["#D97706","#93C5FD",BLUE])
        fig.update_coloraxes(showscale=False);fig.update_traces(textposition="outside");fig.update_yaxes(range=[0,5.5])
        chart(fig,330)
    with right:
        section("Low-score review share")
        fig=px.bar(dr,x="delivery_bucket",y="pct_1_2_star",text_auto=".1%",color_discrete_sequence=["#B91C1C"])
        fig.update_traces(textposition="outside",hovertemplate="%{x}<br>1–2 star share: %{y:.1%}<extra></extra>");fig.update_yaxes(tickformat=".0%")
        chart(fig,330)
    if pd.notna(diff):st.markdown(f'<div class="insight">Orders delivered 8+ days late received an average review score {diff:.2f} points lower than orders delivered on time or early. This is an observed association, not proof of causation.</div>',unsafe_allow_html=True)
    st.dataframe(dr.astype({"delivery_bucket":"string"}),use_container_width=True,hide_index=True)
    st.markdown('<div class="footnote">Review scores are averaged per order first. The comparison includes delivered orders with a review and valid delivery dates.</div>',unsafe_allow_html=True)

elif page == "Seller scorecard":
    header("Partner performance","Seller scorecard","Monitor seller contribution and performance against configurable planning thresholds.")
    s=D["seller"].copy();s["seller_short"]=s.seller_id.astype(str).str[:8]
    a,b=st.columns([1,2])
    with a: rag=st.multiselect("Performance status",["GREEN","AMBER","RED"],default=["GREEN","AMBER","RED"])
    with b: states=st.multiselect("Seller state",sorted(s.seller_state.dropna().unique()))
    sf=s[s.rag_status.isin(rag)].copy()
    if states:sf=sf[sf.seller_state.isin(states)]
    counts=s.rag_status.value_counts();att=float(s.attainment_pct.mean()) if len(s) else float("nan")
    cols=st.columns(5)
    vals=[("Sellers",f"{len(s):,}","In analysis window"),("Green",f"{counts.get('GREEN',0):,}","All criteria met"),("Amber",f"{counts.get('AMBER',0):,}","One criterion missed"),("Red",f"{counts.get('RED',0):,}","Two or more missed"),("Avg. target attainment",f"{att:.1%}" if pd.notna(att) else "—","Average seller attainment")]
    for c,(a,b,d) in zip(cols,vals):
        with c:kpi(a,b,d)
    left,right=st.columns([.8,1.5],gap="medium")
    with left:
        section("Seller status distribution")
        fig=px.pie(pd.DataFrame({"status":["GREEN","AMBER","RED"],"count":[counts.get(x,0) for x in ["GREEN","AMBER","RED"]]}),names="status",values="count",hole=.68,color="status",color_discrete_map={"GREEN":GREEN,"AMBER":AMBER,"RED":RED})
        fig.update_traces(textinfo="label+value",textposition="outside");chart(fig,310)
    with right:
        section("Delivery and review performance")
        fig=px.scatter(sf,x="late_delivery_rate",y="review_score",size="gms_brl",color="rag_status",hover_name="seller_short",color_discrete_map={"GREEN":GREEN,"AMBER":AMBER,"RED":RED})
        fig.update_xaxes(tickformat=".0%");fig.update_yaxes(range=[0,5.5]);chart(fig,310)
    section("Seller detail")
    cols=["seller_short","seller_state","gms_brl","avg_monthly_gms_brl","target_monthly_gms_brl","attainment_pct","late_delivery_rate","review_score","criteria_failed","rag_status"]
    st.dataframe(sf[cols].sort_values("gms_brl",ascending=False).style.format({"gms_brl":"R$ {:,.0f}","avg_monthly_gms_brl":"R$ {:,.0f}","target_monthly_gms_brl":"R$ {:,.0f}","attainment_pct":"{:.1%}","late_delivery_rate":"{:.1%}","review_score":"{:.2f}"}),use_container_width=True,hide_index=True)
    st.markdown('<div class="footnote">GREEN = no criteria missed; AMBER = one; RED = two or more. Thresholds are planning assumptions in config/targets.json. Seller late rate is calculated on delivered item lines.</div>',unsafe_allow_html=True)

elif page == "Forecast & data health":
    header("Planning & controls","Forecast outlook & data health","A historical forecasting workflow evaluated against rolling-origin baselines, alongside source-data quality checks.")
    f=D["forecast"].copy();bt=D["backtest"].copy();tot=f[f.category=="TOTAL"].sort_values("month")
    next3=float(tot.forecast_gms_brl.sum()) if len(tot) else 0
    method=str(tot.method.iloc[0]) if len(tot) else "Not available"
    best=float(bt.WAPE_pct.min()) if len(bt) and "WAPE_pct" in bt else float("nan")
    q=D["quality"];failed=int((q.status=="FAIL").sum()) if "status" in q else 0
    cols=st.columns(4)
    vals=[("Next 3 months forecast",money(next3),"Total forecast GMS"),("Selected method",method,"Chosen by rolling-origin WAPE"),("Best backtest WAPE",f"{best:.1f}%" if pd.notna(best) else "—","Lower is better"),("Data quality","All checks pass" if failed==0 else f"{failed} failed",f"{len(q)} checks evaluated")]
    for c,(a,b,d) in zip(cols,vals):
        with c:kpi(a,b,d)
    left,right=st.columns([1.5,1],gap="medium")
    with left:
        section("Historical GMS and forecast")
        hist=monthly[["month","gms_brl"]].rename(columns={"gms_brl":"value"})
        fig=go.Figure();fig.add_scatter(x=hist.month,y=hist.value,mode="lines+markers",name="Actual",line=dict(color=BLUE,width=2.5),marker=dict(size=5))
        fig.add_scatter(x=tot.month,y=tot.forecast_gms_brl,mode="lines+markers",name="Forecast",line=dict(color=AMBER,width=2.5,dash="dash"),marker=dict(size=6))
        fig.update_yaxes(tickprefix="R$ ");chart(fig,335)
    with right:
        section("Rolling-origin model comparison")
        if len(bt):
            fig=px.bar(bt.sort_values("WAPE_pct"),x="WAPE_pct",y="method",orientation="h",text_auto=".1f",color_discrete_sequence=[BLUE])
            fig.update_traces(texttemplate="%{x:.1f}%",textposition="outside");fig.update_xaxes(ticksuffix="%");chart(fig,335)
        else:st.info("No backtest results are available.")
    section("Backtest summary");st.dataframe(bt,use_container_width=True,hide_index=True)
    section("Data quality checks");st.dataframe(q,use_container_width=True,hide_index=True)
    st.markdown('<div class="footnote">Forecasts use historical 2017–2018 Olist data. They demonstrate a modelling workflow, not a current marketplace outlook. Category forecasts should be interpreted cautiously.</div>',unsafe_allow_html=True)
