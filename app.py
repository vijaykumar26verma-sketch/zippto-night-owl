"""Zippto Night Owl interactive dashboard. Run streamlit run app.py."""
import streamlit as st
import pandas as pd
import plotly.express as px
from analysis import prepare, units, answers, experiment, LAUNCH

st.set_page_config(page_title="Zippto Night Owl",page_icon="🌙",layout="wide")
st.markdown("""<style>
[data-testid="stMetric"] {background:#172643; padding:14px; border-radius:12px;}
[data-testid="stMetric"] * {color:#f4f7ff !important;}
</style>""",unsafe_allow_html=True)

@st.cache_data(show_spinner="Preparing and validating 340k source rows…")
def get_data():
    o,l,a,c,q=prepare()
    # Keep only dashboard-relevant columns in cached data.
    cols=['order_id','customer_id','city','store_id','date','ts','week','hour','band','experiment_group',
          'gmv','refund','net_gmv','discount','delivery_fee','net_revenue','rider_cost','packaging','store_cost',
          'margin','margin_refund_adjusted','on_time','variable_margin']
    return o[cols],l,a,c,q

o,ledger,assignment,customers,audit=get_data()
p=o[o.ts.ge(LAUNCH)]
st.title("🌙 Zippto Night Owl")
st.caption("Business performance | 28 Sep – 22 Nov 2026 • delivered orders • INR • IST")
city=st.sidebar.multiselect("City",sorted(p.city.unique()),default=sorted(p.city.unique()))
band=st.sidebar.multiselect("Hour band",["Day","Night"],default=["Day","Night"])
week=st.sidebar.multiselect("Week",list(range(9,17)),default=list(range(9,17)))
group=st.sidebar.multiselect("Experiment group",["control","free_delivery"],default=["control","free_delivery"])
d=p[p.city.isin(city)&p.band.isin(band)&p.week.isin(week)&p.experiment_group.isin(group)]
st.sidebar.caption("Night = 00:00–03:59 IST. Fixed store costs are allocated on the full data before filtering.")
overview,detail,experiment_tab,method=st.tabs(["Overview","City & hour drill-down","Experiment","Quality & answers"])
with overview:
    if d.empty:
        st.info("No orders match these filters.")
    else:
        metrics=[("Orders",f"{len(d):,}"),("Gross GMV",f"₹{d.gmv.sum()/1e6:,.2f}M"),("Net GMV",f"₹{d.net_gmv.sum()/1e6:,.2f}M"),("AOV",f"₹{d.gmv.mean():,.2f}"),
                 ("Margin / order",f"₹{d.margin.mean():,.2f}"),("Repeat rate",f"{100*d.groupby('customer_id').size().ge(2).mean():.2f}%"),
                 ("On-time delivery",f"{100*d.on_time.mean():.2f}%")]
        for section in (metrics[:4], metrics[4:]):
            for col,(name,val) in zip(st.columns(len(section)),section):col.metric(name,val)
        st.caption("Repeat rate = share of customers with ≥2 orders within the selected filters. AOV uses pre-refund GMV.")
        left,right=st.columns(2)
        with left:
            st.plotly_chart(px.bar(units(d,'band'),x='band',y='margin_per_order',color='band',
                color_discrete_map={'Day':'#26a69a','Night':'#ff7d77'},title='Contribution per order (₹)',text_auto='.2f'),width="stretch")
        with right:
            st.plotly_chart(px.bar(units(d,['city','band']),x='city',y='margin_per_order',color='band',barmode='group',
                title='Margin by city & hour band (₹)',color_discrete_map={'Day':'#26a69a','Night':'#ff7d77'}),width="stretch")
        st.plotly_chart(px.line(units(d,['week','band']),x='week',y='orders',color='band',markers=True,title='Orders by week'),width="stretch")
        st.plotly_chart(px.line(units(d,['week','band']),x='week',y='margin_per_order',color='band',markers=True,title='Margin per order by week (₹)'),width="stretch")
with detail:
    st.subheader("Explore the filtered data")
    if d.empty: st.info("No matching orders.")
    else:
        drill=st.selectbox("Drill down by",["city","hour","store_id","week","experiment_group"])
        t=units(d,[drill,'band']) if drill!='hour' else units(d,'hour')
        st.plotly_chart(px.bar(t,x=drill,y='margin_per_order',color='band' if 'band' in t.columns else None,
            barmode='group',title='Contribution margin per order (₹)'),width="stretch")
        st.dataframe(t.round(2),hide_index=True,width="stretch")
        st.download_button("Download filtered summary",t.to_csv(index=False),"zippto_filtered_summary.csv","text/csv")
        st.caption("Store costs are allocated on each occupied store-night; any empty costs are pooled by city-week and included before filtering.")
with experiment_tab:
    st.subheader("Free delivery experiment: intent to treat")
    st.caption("Experiment uses all assigned users (including those with zero orders), full launch period; sidebar filters do not change inference.")
    e,b,_,w,novelty,fees=experiment(o,assignment,customers)
    st.dataframe(e.round(5),hide_index=True,width="stretch")
    st.plotly_chart(px.line(w,x='week',y=['control','free_delivery'],markers=True,title='Night orders per assigned user by week'),width="stretch")
    st.plotly_chart(px.scatter(w,x='week',y='difference',error_y=w.ci_high-w.difference,error_y_minus=w.difference-w.ci_low,
                    title='Weekly treatment difference (95% CI)').add_hline(y=0,line_dash="dash"),width="stretch")
    st.markdown("**Randomisation and novelty checks**")
    st.dataframe(b.round(5),hide_index=True,width="stretch")
    st.dataframe(novelty.round(5),hide_index=True,width="stretch")
    st.dataframe(fees.round(3),hide_index=True,width="stretch")
    st.caption("User-level Welch/delta-method inference; AOV and margin per order are ratios of totals. Confidence intervals are unadjusted. Shared store costs may violate independent outcomes.")
with method:
    st.subheader("Data quality audit")
    st.dataframe(audit,hide_index=True,width="stretch")
    st.write(f"Store-night ledger: {len(ledger):,} scheduled, {ledger.orders.eq(0).sum():,} empty; total fixed cost ₹{ledger.cost.sum():,.0f}.")
    st.subheader("12 business questions")
    st.dataframe(answers(o,audit,assignment),hide_index=True,width="stretch")
    st.markdown("**Cost-sheet formula:** 22% × (GMV − discount) + delivery fee − rider − packaging − allocated night-store cost. Refunds reduce net GMV; refund-adjusted margin sensitivity is included separately.")
