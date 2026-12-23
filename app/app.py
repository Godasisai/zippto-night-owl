"""
Zippto Night Owl — Interactive Executive Dashboard
India AI Open Round 2 | Data Analyst (Gen AI) | Build

Covers:
  - M1: Data Quality Audit (before/after funnel, planted issues)
  - M2: Unit Economics (waterfall, hour band, city, store breakeven, what-if simulator)
  - M3: All 12 Business Questions + exact SQL queries
  - M4: Free Delivery Experiment Readout (SRM, balance, CIs, novelty decay, HTE)
  - M5: Interactive KPI Dashboard with filters & drill-down
  - M7: AI Judgment log
  - Bonus: Halo/daytime check, 4-week demand forecast, Ask the Data chat (zero-API-key live analytics)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"

STORE_NIGHT_COST = 2300.0
PACKAGING_COST = 7.0
GM_RATE = 0.22

PALETTE = {
    "Night": "#1E293B",
    "Day": "#0EA5E9",
    "Profit": "#10B981",
    "Loss": "#EF4444",
    "Accent": "#6366F1",
    "Warn": "#F59E0B",
    "Control": "#0EA5E9",
    "Treatment": "#8B5CF6",
    "Muted": "#64748B",
}

st.markdown(
    """
    <style>
      .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
      div[data-testid="stMetric"] {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 12px 16px;
      }
      div[data-testid="stMetricLabel"] { font-size: 0.80rem; color: #475569; font-weight: 600; }
      div[data-testid="stMetricValue"] { font-size: 1.45rem; font-weight: 700; color: #0F172A; }
      .decision-banner {
        background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%);
        color: #F8FAFC;
        border-radius: 12px;
        padding: 18px 22px;
        margin-bottom: 1rem;
        border-left: 6px solid #10B981;
      }
      .decision-banner h3 { margin: 0 0 6px 0; font-size: 1.15rem; color: #FFFFFF; }
      .decision-banner p { margin: 0; font-size: 0.92rem; color: #CBD5E1; line-height: 1.45; }
      .badge-loss { color: #FCA5A5; font-weight: 700; }
      .badge-win { color: #6EE7B7; font-weight: 700; }
      .small-note { font-size: 0.82rem; color: #64748B; }
    </style>
    """,
    unsafe_allow_html=True,
)


def fmt_inr(val: float, decimals: int = 0) -> str:
    sign = "-" if val < 0 else ""
    v = abs(val)
    if v >= 1e7:
        return f"{sign}₹{v/1e7:,.2f} Cr"
    if v >= 1e5:
        return f"{sign}₹{v/1e5:,.2f} L"
    return f"{sign}₹{v:,.{decimals}f}"


@st.cache_data(show_spinner=False)
def load_data():
    deliv = pd.read_parquet(PROC / "clean_delivered_orders.parquet")
    sn = pd.read_parquet(PROC / "store_nights.parquet")
    cust = pd.read_parquet(PROC / "customers.parquet")
    exp = pd.read_parquet(PROC / "experiment_assignment.parquet")
    with open(PROC / "data_quality_log.json") as f:
        dq = json.load(f)
    with open(PROC / "q12_answers.json") as f:
        q12 = json.load(f)
    with open(PROC / "analysis_results.json") as f:
        ar = json.load(f)
    daily_hist = pd.read_csv(PROC / "night_daily_history.csv")
    daily_fcst = pd.read_csv(PROC / "night_daily_forecast.csv")
    weekly_nov = pd.read_csv(PROC / "exp_weekly_novelty.csv")
    store_ue = pd.read_csv(PROC / "ue_store_night.csv")
    return deliv, sn, cust, exp, dq, q12, ar, daily_hist, daily_fcst, weekly_nov, store_ue


deliv, sn_all, cust, exp_df, dq, q12, ar, daily_hist, daily_fcst, weekly_nov, store_ue = load_data()

# ======================================================================
# SIDEBAR FILTERS
# ======================================================================
with st.sidebar:
    st.markdown("## 🦉 Zippto Night Owl")
    st.caption("India AI Open · Round 2 Analytics")
    st.divider()

    period_choice = st.radio(
        "Time Window",
        ["Since Launch (Weeks 9–16)", "All 16 Weeks (Weeks 1–16)", "Pre-Launch (Weeks 1–8)"],
        index=0,
    )
    all_cities = sorted(deliv["city"].unique().tolist())
    sel_cities = st.multiselect("City", all_cities, default=all_cities)

    all_bands = [
        "Night (00-04)",
        "Morning (06-12)",
        "Afternoon (12-17)",
        "Evening Peak (17-22)",
        "Late Evening (22-24)",
    ]
    sel_bands = st.multiselect("Hour Band", all_bands, default=all_bands)

    all_groups = ["free_delivery", "control"]
    sel_groups = st.multiselect("Experiment Group", all_groups, default=all_groups)

    if period_choice == "Since Launch (Weeks 9–16)":
        wk_min, wk_max = 9, 16
    elif period_choice == "Pre-Launch (Weeks 1–8)":
        wk_min, wk_max = 1, 8
    else:
        wk_min, wk_max = 1, 16

    sel_weeks = st.slider("Week Range", min_value=wk_min, max_value=wk_max, value=(wk_min, wk_max))

    cm_basis = st.selectbox(
        "Contribution Margin Basis",
        [
            "Cost Sheet Exact (no refund deduction)",
            "Refund-Adjusted (22% margin on refund)",
            "Full Refund Write-Off (100% refund loss)",
        ],
        index=0,
        help="cost_sheet.json defines Net Revenue = 22% × (GMV − discount) + delivery fee. Use sensitivity options to stress-test refund impact.",
    )

    st.divider()
    st.caption("Dataset: 340,249 raw → **316,981** clean delivered orders (3 Aug – 22 Nov 2026, IST).")
    st.caption("Night window: **00:00–04:00 IST** · Launch: **28 Sep 2026**.")

# Apply filters
f = deliv[
    (deliv["city"].isin(sel_cities))
    & (deliv["hour_band"].isin(sel_bands))
    & (deliv["experiment_group"].isin(sel_groups))
    & (deliv["week_num"].between(sel_weeks[0], sel_weeks[1]))
].copy()

# Filter store-nights to match city & post-launch weeks when Night band is included
sn_f = sn_all[
    (sn_all["city"].isin(sel_cities))
    & (sn_all["week_num"].between(max(9, sel_weeks[0]), sel_weeks[1]))
].copy()
include_store_cost = ("Night (00-04)" in sel_bands) and (sel_weeks[1] >= 9) and (len(sel_groups) == 2)
# If only one experiment group is selected, prorate fixed store cost by order share (avoid double-counting!)
if ("Night (00-04)" in sel_bands) and (sel_weeks[1] >= 9):
    if len(sel_groups) == 2:
        alloc_store_cost = float(sn_f["store_night_cost"].sum())
    else:
        night_all_orders = len(
            deliv[
                (deliv["city"].isin(sel_cities))
                & (deliv["is_night"] == 1)
                & (deliv["week_num"].between(max(9, sel_weeks[0]), sel_weeks[1]))
            ]
        )
        night_sel_orders = int(f["is_night"].sum())
        share = (night_sel_orders / night_all_orders) if night_all_orders > 0 else 0.0
        alloc_store_cost = float(sn_f["store_night_cost"].sum()) * share
else:
    alloc_store_cost = 0.0


def calc_cm_total(df_sub: pd.DataFrame, fixed_store_cost: float) -> float:
    base = float(df_sub["net_revenue"].sum() - df_sub["rider_cost_per_order"].sum() - df_sub["packaging_cost"].sum())
    if cm_basis.startswith("Refund-Adjusted"):
        base -= GM_RATE * float(df_sub["refund_amount"].sum())
    elif cm_basis.startswith("Full Refund"):
        base -= float(df_sub["refund_amount"].sum())
    return base - fixed_store_cost


# ======================================================================
# HEADER + CFO DECISION BANNER
# ======================================================================
st.markdown("# 🦉 Zippto Night Owl: Profitability & Experiment Dashboard")
st.markdown(
    """
    <div class="decision-banner">
      <h3>Executive Verdict: Keep Night Owl in Bengaluru & Mumbai, End Free Delivery Immediately, Pause Gurugram & Hyderabad</h3>
      <p>
        Night orders lose <span class="badge-loss">−₹6.32 L (−₹21.52/order)</span> overall, driven by <b>₹20.61 L fixed store-night costs</b> — not variable economics (variable margin is <b>+₹48.71/order</b>).
        Hyderabad (−₹52.14) and Gurugram (−₹50.65) drive <b>83.8% of total losses</b>. Free delivery's +14.85% lift <b>decayed to −0.03% by Week 16</b> while burning ₹129/incremental order.
        Ending free delivery & focusing on BLR+MUM turns Night Owl <span class="badge-win">profitable (+₹69.3 K / 8 wks, +₹3.90/order)</span>.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

if len(f) == 0:
    st.warning("No orders match the current filter selection. Please widen your sidebar filters.")
    st.stop()

# ======================================================================
# TABS
# ======================================================================
tab_ov, tab_ue, tab_exp, tab_dq, tab_bonus, tab_chat = st.tabs(
    [
        "📊 Executive Overview",
        "💰 Unit Economics & Drill-Down",
        "🧪 Experiment Readout (M4)",
        "🧹 Data Quality & 12 Qs",
        "🔮 Halo, Forecast & AI Log",
        "💬 Ask the Data",
    ]
)

# ======================================================================
# TAB 1: EXECUTIVE OVERVIEW
# ======================================================================
with tab_ov:
    total_orders = len(f)
    gross_gmv = float(f["gmv"].sum())
    refund_gmv = float(f["refund_amount"].sum())
    net_gmv = gross_gmv - refund_gmv
    aov = gross_gmv / total_orders
    total_cm = calc_cm_total(f, alloc_store_cost)
    cm_per_order = total_cm / total_orders
    on_time_pct = 100.0 * float(f["on_time"].mean())
    refund_rate_pct = 100.0 * refund_gmv / gross_gmv if gross_gmv else 0.0
    cust_counts = f.groupby("customer_id").size()
    repeat_rate = 100.0 * float((cust_counts >= 2).mean()) if len(cust_counts) else 0.0

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Delivered Orders", f"{total_orders:,}", f"{100*f['is_night'].mean():.1f}% night")
    k2.metric("Net GMV", fmt_inr(net_gmv), f"Refund: {refund_rate_pct:.2f}%")
    k3.metric("AOV (GMV)", f"₹{aov:,.2f}")
    k4.metric("CM / Order", f"₹{cm_per_order:,.2f}", fmt_inr(total_cm), delta_color="normal" if cm_per_order >= 0 else "inverse")
    k5.metric("Repeat Rate", f"{repeat_rate:.1f}%", f"{len(cust_counts):,} users")
    k6.metric("On-Time %", f"{on_time_pct:.2f}%", f"Avg {f['delivered_minutes'].mean():.1f}m / {f['promised_minutes'].mean():.1f}m SLA")

    if len(sel_groups) == 1:
        st.caption(
            f"Note: Single experiment group selected (`{sel_groups[0]}`). Fixed night store cost is prorated proportionally to this group's share of night orders so it isn't double-counted."
        )

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Weekly Orders: Night vs Day")
        wk = f.groupby(["week_num", "is_night"], as_index=False).agg(orders=("order_id", "count"))
        wk["Period"] = wk["is_night"].map({1: "Night (00–04)", 0: "Day (04–24)"})
        wk["Week"] = "W" + wk["week_num"].astype(str)
        fig_wk = px.bar(
            wk,
            x="Week",
            y="orders",
            color="Period",
            color_discrete_map={"Night (00–04)": PALETTE["Night"], "Day (04–24)": PALETTE["Day"]},
            barmode="stack",
            labels={"orders": "Delivered Orders"},
        )
        fig_wk.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.12))
        st.plotly_chart(fig_wk, width="stretch")

    with c2:
        st.subheader("CM per Order by City (Night vs Day)")
        city_cmp_rows = []
        for c_name in sel_cities:
            for is_n in [0, 1]:
                sub = f[(f["city"] == c_name) & (f["is_night"] == is_n)]
                if len(sub) == 0:
                    continue
                if is_n == 1 and sel_weeks[1] >= 9:
                    sn_c = float(sn_f[sn_f["city"] == c_name]["store_night_cost"].sum())
                    if len(sel_groups) == 1:
                        denom = len(
                            deliv[
                                (deliv["city"] == c_name)
                                & (deliv["is_night"] == 1)
                                & (deliv["week_num"].between(max(9, sel_weeks[0]), sel_weeks[1]))
                            ]
                        )
                        sn_c = sn_c * (len(sub) / denom) if denom else 0.0
                else:
                    sn_c = 0.0
                cm_t = calc_cm_total(sub, sn_c)
                city_cmp_rows.append(
                    {
                        "City": c_name,
                        "Period": "Night (00–04)" if is_n == 1 else "Day (04–24)",
                        "Orders": len(sub),
                        "CM / Order (₹)": round(cm_t / len(sub), 2),
                    }
                )
        cdf = pd.DataFrame(city_cmp_rows)
        if len(cdf):
            fig_cm = px.bar(
                cdf,
                x="City",
                y="CM / Order (₹)",
                color="Period",
                barmode="group",
                text="CM / Order (₹)",
                color_discrete_map={"Night (00–04)": PALETTE["Night"], "Day (04–24)": PALETTE["Day"]},
            )
            fig_cm.update_traces(texttemplate="₹%{text:.1f}", textposition="outside")
            fig_cm.add_hline(y=0, line_dash="dash", line_color="#94A3B8")
            fig_cm.update_layout(height=340, margin=dict(l=10, r=10, t=20, b=10), legend=dict(orientation="h", y=1.12))
            st.plotly_chart(fig_cm, width="stretch")

    st.subheader("Filtered Drill-Down Table (City × Period)")
    dd_rows = []
    for c_name in sel_cities:
        for is_n in [1, 0]:
            sub = f[(f["city"] == c_name) & (f["is_night"] == is_n)]
            if len(sub) == 0:
                continue
            if is_n == 1 and sel_weeks[1] >= 9:
                sn_c = float(sn_f[sn_f["city"] == c_name]["store_night_cost"].sum())
                if len(sel_groups) == 1:
                    denom = len(
                        deliv[
                            (deliv["city"] == c_name)
                            & (deliv["is_night"] == 1)
                            & (deliv["week_num"].between(max(9, sel_weeks[0]), sel_weeks[1]))
                        ]
                    )
                    sn_c = sn_c * (len(sub) / denom) if denom else 0.0
            else:
                sn_c = 0.0
            cm_t = calc_cm_total(sub, sn_c)
            dd_rows.append(
                {
                    "City": c_name,
                    "Period": "Night (00–04)" if is_n == 1 else "Day (04–24)",
                    "Orders": len(sub),
                    "Gross GMV (₹)": round(sub["gmv"].sum(), 0),
                    "Net GMV (₹)": round(sub["net_gmv"].sum(), 0),
                    "AOV (₹)": round(sub["gmv"].mean(), 2),
                    "On-Time %": round(100 * sub["on_time"].mean(), 2),
                    "Refund %": round(100 * sub["refund_amount"].sum() / sub["gmv"].sum(), 2),
                    "Store Cost / Ord (₹)": round(sn_c / len(sub), 2),
                    "CM / Order (₹)": round(cm_t / len(sub), 2),
                    "Total CM (₹)": round(cm_t, 0),
                }
            )
    if dd_rows:
        st.dataframe(pd.DataFrame(dd_rows), width="stretch", hide_index=True)

# ======================================================================
# TAB 2: UNIT ECONOMICS & DRILL-DOWN
# ======================================================================
with tab_ue:
    st.subheader("Night vs Day Unit Economics Bridge (Post-Launch, Per Order)")
    post_n = deliv[(deliv["is_post_launch"] == 1) & (deliv["is_night"] == 1)]
    post_d = deliv[(deliv["is_post_launch"] == 1) & (deliv["is_night"] == 0)]

    n_gp = GM_RATE * (post_n["gmv"] - post_n["discount"]).mean()
    n_fee = post_n["delivery_fee"].mean()
    n_rider = -post_n["rider_cost_per_order"].mean()
    n_pkg = -PACKAGING_COST
    n_store = -sn_all["store_night_cost"].sum() / len(post_n)
    n_cm = n_gp + n_fee + n_rider + n_pkg + n_store

    d_gp = GM_RATE * (post_d["gmv"] - post_d["discount"]).mean()
    d_fee = post_d["delivery_fee"].mean()
    d_rider = -post_d["rider_cost_per_order"].mean()
    d_pkg = -PACKAGING_COST
    d_cm = d_gp + d_fee + d_rider + d_pkg

    w1, w2 = st.columns(2)
    with w1:
        fig_wn = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=["relative", "relative", "total", "relative", "relative", "relative", "total"],
                x=["22% Goods<br>Margin", "Delivery<br>Fee", "Net<br>Revenue", "Rider<br>Cost", "Packaging", "Night Store<br>Cost", "CM /<br>Order"],
                y=[n_gp, n_fee, 0, n_rider, n_pkg, n_store, 0],
                text=[f"+₹{n_gp:.1f}", f"+₹{n_fee:.1f}", f"₹{n_gp+n_fee:.1f}", f"−₹{abs(n_rider):.1f}", f"−₹{abs(n_pkg):.1f}", f"−₹{abs(n_store):.1f}", f"₹{n_cm:.2f}"],
                textposition="outside",
                increasing={"marker": {"color": PALETTE["Profit"]}},
                decreasing={"marker": {"color": PALETTE["Loss"]}},
                totals={"marker": {"color": PALETTE["Night"]}},
            )
        )
        fig_wn.update_layout(title="Night (00–04 IST) Waterfall — ₹/order", height=370, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_wn, width="stretch")

    with w2:
        fig_wd = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=["relative", "relative", "total", "relative", "relative", "total"],
                x=["22% Goods<br>Margin", "Delivery<br>Fee", "Net<br>Revenue", "Rider<br>Cost", "Packaging", "CM /<br>Order"],
                y=[d_gp, d_fee, 0, d_rider, d_pkg, 0],
                text=[f"+₹{d_gp:.1f}", f"+₹{d_fee:.1f}", f"₹{d_gp+d_fee:.1f}", f"−₹{abs(d_rider):.1f}", f"−₹{abs(d_pkg):.1f}", f"₹{d_cm:.2f}"],
                textposition="outside",
                increasing={"marker": {"color": PALETTE["Profit"]}},
                decreasing={"marker": {"color": PALETTE["Loss"]}},
                totals={"marker": {"color": PALETTE["Day"]}},
            )
        )
        fig_wd.update_layout(title="Day (04–24 IST) Waterfall — ₹/order", height=370, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_wd, width="stretch")

    st.info(
        "**Key Insight on SLA Illusion (On-Time %):** Night looks more punctual (**80.31%** on-time vs **66.58%** day), "
        "but that is because **night orders promise 15 min** (actual avg **12.51 min**) while **day orders promise 10 min** (actual avg **9.12 min**). "
        "Night is actually **3.39 min slower**."
    )

    u1, u2 = st.columns(2)
    with u1:
        st.subheader("CM / Order by Hour Band")
        hb_df = pd.DataFrame(ar["unit_economics"]["hour_band"])
        fig_hb = px.bar(
            hb_df,
            x="hour_band",
            y="cm_per_order",
            color=hb_df["cm_per_order"].apply(lambda x: "Positive" if x >= 0 else "Negative"),
            color_discrete_map={"Positive": PALETTE["Profit"], "Negative": PALETTE["Loss"]},
            text="cm_per_order",
            labels={"hour_band": "Hour Band (IST)", "cm_per_order": "CM / Order (₹)"},
        )
        fig_hb.update_traces(texttemplate="₹%{text:.2f}", textposition="outside")
        fig_hb.add_hline(y=0, line_dash="dash", line_color="#64748B")
        fig_hb.update_layout(height=340, showlegend=False, margin=dict(l=10, r=10, t=15, b=10))
        st.plotly_chart(fig_hb, width="stretch")

    with u2:
        st.subheader("Store-Night Volume vs Breakeven (16 Night Stores)")
        fig_sn = px.scatter(
            store_ue,
            x="orders_per_night",
            y="cm_per_order",
            color="city",
            size="night_orders",
            hover_name="store_id",
            hover_data={"orders_per_night": ":.1f", "breakeven_orders_per_night": ":.1f", "cm_per_order": ":.2f", "cm_total": ":,.0f"},
            labels={"orders_per_night": "Avg Night Orders / Store-Night", "cm_per_order": "CM / Night Order (₹)"},
        )
        fig_sn.add_hline(y=0, line_dash="dash", line_color="#EF4444", annotation_text="Breakeven (CM=₹0)")
        fig_sn.add_vline(x=37.1, line_dash="dot", line_color="#10B981", annotation_text="₹25-fee BE (37.1)")
        fig_sn.add_vline(x=61.7, line_dash="dot", line_color="#8B5CF6", annotation_text="Free-del BE (61.7)")
        fig_sn.update_layout(height=340, margin=dict(l=10, r=10, t=15, b=10))
        st.plotly_chart(fig_sn, width="stretch")

    st.subheader("🎛️ Interactive CFO What-If Simulator (8-Week Night Profitability)")
    s1, s2, s3, s4 = st.columns(4)
    sim_fee = s1.slider("Night Delivery Fee (₹)", 0, 50, 25, step=5)
    sim_blr_stores = s2.slider("BLR+MUM Night Stores (max 8)", 2, 8, 8)
    sim_gh_stores = s3.slider("GUR+HYD Night Stores (max 8)", 0, 8, 0)
    sim_elast = s4.slider("Volume Retained (%)", 60, 115, 100, step=5, help="Demand sensitivity relative to current ₹25-fee control baseline.")

    # Compute simulated 8-week CM using control-arm per-user order rates
    city_ctrl = {}
    for c_name in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        n_c = len(cust.merge(exp_df, on="customer_id").query("city == @c_name and experiment_group == 'control'"))
        n_all = len(cust.query("city == @c_name"))
        sub_c = post_n[(post_n["city"] == c_name) & (post_n["experiment_group"] == "control")]
        ord_8w = (len(sub_c) / n_c) * n_all * (sim_elast / 100.0)
        cm_ex_fee = float((sub_c["cm_before_store"] - sub_c["delivery_fee"]).mean())
        city_ctrl[c_name] = (ord_8w, cm_ex_fee)

    bm_ord = (city_ctrl["Bengaluru"][0] + city_ctrl["Mumbai"][0]) * (1.0 if sim_blr_stores > 0 else 0.0)
    bm_cm_var = (
        city_ctrl["Bengaluru"][0] * (city_ctrl["Bengaluru"][1] + sim_fee)
        + city_ctrl["Mumbai"][0] * (city_ctrl["Mumbai"][1] + sim_fee)
    )
    gh_ord = (city_ctrl["Gurugram"][0] + city_ctrl["Hyderabad"][0]) * (1.0 if sim_gh_stores > 0 else 0.0)
    gh_cm_var = (
        (city_ctrl["Gurugram"][0] * (city_ctrl["Gurugram"][1] + sim_fee) + city_ctrl["Hyderabad"][0] * (city_ctrl["Hyderabad"][1] + sim_fee))
        if sim_gh_stores > 0
        else 0.0
    )
    sim_store_cost = (sim_blr_stores + sim_gh_stores) * 56 * STORE_NIGHT_COST
    sim_total_ord = bm_ord + gh_ord
    sim_cm_total = bm_cm_var + gh_cm_var - sim_store_cost
    sim_cm_per_ord = sim_cm_total / sim_total_ord if sim_total_ord > 0 else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Simulated 8-Wk Orders", f"{sim_total_ord:,.0f}")
    m2.metric("Fixed Store Cost (8 wk)", fmt_inr(sim_store_cost))
    m3.metric("Simulated 8-Wk CM", fmt_inr(sim_cm_total), delta=fmt_inr(sim_cm_total + 631513.43) + " vs status quo")
    m4.metric("Simulated CM / Order", f"₹{sim_cm_per_ord:,.2f}")

    st.caption("Pre-built strategic scenarios:")
    st.dataframe(pd.DataFrame(ar["unit_economics"]["scenarios"]), width="stretch", hide_index=True)

# ======================================================================
# TAB 3: EXPERIMENT READOUT (M4)
# ======================================================================
with tab_exp:
    e = ar["experiment"]
    st.subheader("Free Delivery vs Control — Randomisation & Outcome Summary")

    rc1, rc2, rc3, rc4 = st.columns(4)
    rc1.metric("SRM Check (50/50 split)", "PASS ✓" if e["srm"]["passed"] else "FAIL", f"χ²={e['srm']['chi2']}, p={e['srm']['p_value']:.3f}")
    rc2.metric("Pooled Night Orders Lift", f"+{e['night_orders_per_user']['rel_lift_pct']:.2f}%", f"p={e['night_orders_per_user']['p_value']:.2e}")
    rc3.metric("Week 16 Lift (Novelty Check)", f"{weekly_nov.iloc[-1]['lift_pct']:+.2f}%", f"p={weekly_nov.iloc[-1]['p_value']:.3f} (decayed!)")
    rc4.metric("Incremental CM / Inc Order", f"₹{e['incremental_cm_per_incremental_order_inr']:,.2f}", fmt_inr(e["incremental_cm_before_store_inr"]) + " total", delta_color="inverse")

    # Weekly Novelty Effect chart
    st.subheader("🚨 Novelty Decay: Weekly Lift (Free Delivery vs Control, Weeks 9–16)")
    fig_nov = go.Figure()
    fig_nov.add_trace(
        go.Scatter(
            x=weekly_nov["week_label"],
            y=weekly_nov["ci_high_pct"],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig_nov.add_trace(
        go.Scatter(
            x=weekly_nov["week_label"],
            y=weekly_nov["ci_low_pct"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(139, 92, 246, 0.16)",
            name="95% CI",
        )
    )
    fig_nov.add_trace(
        go.Scatter(
            x=weekly_nov["week_label"],
            y=weekly_nov["lift_pct"],
            mode="lines+markers+text",
            text=[f"{v:+.1f}%" for v in weekly_nov["lift_pct"]],
            textposition="top center",
            line=dict(color=PALETTE["Treatment"], width=3),
            marker=dict(size=9),
            name="% Lift (Orders/User)",
        )
    )
    fig_nov.add_hline(y=0, line_dash="dash", line_color="#EF4444", annotation_text="0% lift (no effect)")
    fig_nov.update_layout(
        height=370,
        yaxis_title="% Lift vs Control (95% CI)",
        xaxis_title="Week Post-Launch",
        margin=dict(l=10, r=10, t=20, b=10),
    )
    st.plotly_chart(fig_nov, width="stretch")
    st.caption(
        f"Linear decay slope: **{e['novelty_trend']['slope_pp_per_week']} pp/week** (R² = {e['novelty_trend']['r_squared']:.3f}, p = {e['novelty_trend']['p_value']:.4f}). "
        f"Weeks 9–10 avg lift = **+{e['novelty_trend']['w9_w10_avg_lift_pct']:.1f}%** → Weeks 15–16 avg lift = **+{e['novelty_trend']['w15_w16_avg_lift_pct']:.1f}%** (W16 p = 0.994)."
    )

    ec1, ec2 = st.columns(2)
    with ec1:
        st.subheader("Primary & Secondary Outcomes (95% CI)")
        rows = [
            ("Night orders / assigned user", e["night_orders_per_user"]),
            ("Night orders / converter", e["night_freq_among_converters"]),
            ("Night AOV (GMV ₹)", e["night_aov_gmv"]),
            ("Night CM before store / order (₹)", e["night_cm_before_store_per_order"]),
            ("Night CM before store / user (₹)", e["night_cm_before_store_per_user"]),
            ("Day orders / user (post)", e["day_orders_per_user_post"]),
            ("Total CM before store / user (₹)", e["total_cm_before_store_per_user_post"]),
        ]
        out_tbl = pd.DataFrame(
            [
                {
                    "Metric": label,
                    "Free Del": r["treatment_mean"],
                    "Control": r["control_mean"],
                    "Diff": r["diff"],
                    "95% CI": f"[{r['ci_low']:.3f}, {r['ci_high']:.3f}]",
                    "Lift %": f"{r['rel_lift_pct']:+.2f}%",
                    "p-value": f"{r['p_value']:.2e}" if r["p_value"] < 0.001 else f"{r['p_value']:.4f}",
                }
                for label, r in rows
            ]
        )
        st.dataframe(out_tbl, width="stretch", hide_index=True)

    with ec2:
        st.subheader("Heterogeneous Treatment Effect by City")
        hte_df = pd.DataFrame(ar["hte_city"])
        fig_hte = go.Figure(
            go.Bar(
                x=hte_df["city"],
                y=hte_df["lift_pct"],
                error_y=dict(
                    type="data",
                    symmetric=False,
                    array=hte_df["ci_high_pct"] - hte_df["lift_pct"],
                    arrayminus=hte_df["lift_pct"] - hte_df["ci_low_pct"],
                ),
                marker_color=PALETTE["Accent"],
                text=[f"+{v:.1f}%" for v in hte_df["lift_pct"]],
                textposition="outside",
            )
        )
        fig_hte.add_hline(y=0, line_dash="dash", line_color="#94A3B8")
        fig_hte.update_layout(height=300, yaxis_title="Pooled Orders/User Lift (%)", margin=dict(l=10, r=10, t=15, b=10))
        st.plotly_chart(fig_hte, width="stretch")

    st.subheader("Covariate Balance Check (Pre-Launch Weeks 1–8)")
    bal = e["balance"]
    bal_tbl = pd.DataFrame(
        [
            {"Covariate": "Pre-launch orders / user", "Free Del": f"{bal['pre_orders_per_user']['treatment_mean']:.4f}", "Control": f"{bal['pre_orders_per_user']['control_mean']:.4f}", "Diff": f"{bal['pre_orders_per_user']['diff']:+.4f}", "p-value": f"{bal['pre_orders_per_user']['p_value']:.4f}"},
            {"Covariate": "Pre-launch GMV / user (₹)", "Free Del": f"₹{bal['pre_gmv_per_user']['treatment_mean']:,.2f}", "Control": f"₹{bal['pre_gmv_per_user']['control_mean']:,.2f}", "Diff": f"₹{bal['pre_gmv_per_user']['diff']:+,.2f}", "p-value": f"{bal['pre_gmv_per_user']['p_value']:.4f}"},
            {"Covariate": "Tenure (days)", "Free Del": f"{bal['tenure_days']['treatment_mean']:.2f}", "Control": f"{bal['tenure_days']['control_mean']:.2f}", "Diff": f"{bal['tenure_days']['diff']:+.2f}", "p-value": f"{bal['tenure_days']['p_value']:.4f}"},
            {"Covariate": "City distribution (χ²)", "Free Del": "—", "Control": "—", "Diff": f"χ²={bal['city_chi2']}", "p-value": f"{bal['city_p_value']:.4f}"},
        ]
    )
    st.dataframe(bal_tbl, width="stretch", hide_index=True)

# ======================================================================
# TAB 4: DATA QUALITY & 12 QUESTIONS
# ======================================================================
with tab_dq:
    st.subheader("M1: Cleaning Pipeline Funnel (Exact Row Reconciliation)")
    funnel_df = pd.DataFrame(
        {
            "Stage": [
                "Raw orders.csv",
                "After order_id deduplication (−3,702)",
                "After test order removal (−900)",
                "After refund linkage (−10,005 neg rows)",
                "Clean delivered orders (−8,661 cancelled)",
            ],
            "Rows": [
                dq["raw_rows"],
                dq["rows_after_dedup"],
                dq["rows_after_test_removal"],
                dq["non_refund_rows"],
                dq["clean_delivered_orders"],
            ],
        }
    )
    fig_fun = px.funnel(funnel_df, x="Rows", y="Stage", color_discrete_sequence=[PALETTE["Night"]])
    fig_fun.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_fun, width="stretch")

    dq_issues = pd.DataFrame(
        [
            {"Issue": "Duplicate order_id rows", "Rows Affected": f"{dq['duplicate_order_id_rows_removed']:,} ({dq['exact_duplicate_rows']:,} exact + {dq['non_exact_cross_system_dups']:,} cross-system)", "Fix": "Normalize city + UTC→IST first, then deduplicate on order_id (keep app/IST row)"},
            {"Issue": "Mixed UTC & IST timestamps", "Rows Affected": f"{dq['utc_raw_rows']:,} legacy_pos rows ending in 'Z'", "Fix": "Convert UTC→IST (+05:30). Avoids 17,710 night/day flag flips (7,504 false night, 10,206 missed)"},
            {"Issue": "Inconsistent city spellings", "Rows Affected": f"{dq['non_canonical_city_raw_rows']:,} raw rows (13 variants → 4 cities)", "Fix": "Strip/lowercase map (Bangalore/BLR/bengaluru → Bengaluru, Bombay → Mumbai, Gurgaon → Gurugram, Hyd → Hyderabad)"},
            {"Issue": "QA test orders", "Rows Affected": f"{dq['raw_test_rows']:,} raw ({dq['dedup_test_rows_removed']:,} unique, C_TEST_QA, GMV=₹1)", "Fix": "Excluded all is_test = True rows (also removed all 171 discount > GMV anomalies)"},
            {"Issue": "Refunds as separate negative rows", "Rows Affected": f"{dq['dedup_refund_rows_linked']:,} unique '-R' rows (stamped +6h after order)", "Fix": "Linked 100% by base order_id to prevent double counting & mis-bucketing into hours 04–05"},
            {"Issue": "Cancelled orders", "Rows Affected": f"{dq['cancelled_rows_excluded']:,} non-test cancelled rows", "Fix": "Excluded from delivered KPIs per brief (0 refunds attached to cancelled orders)"},
            {"Issue": "Empty store-night grid check", "Rows Affected": f"{dq['total_store_nights']} store-nights ({dq['empty_store_nights']} empty)", "Fix": "Full 16 × 56 night grid built explicitly; ₹20.61 L fixed store cost applied"},
        ]
    )
    st.dataframe(dq_issues, width="stretch", hide_index=True)

    st.divider()
    st.subheader("M3: The 12 Business Questions & Exact SQL Queries")
    for q_key in [f"Q{i}" for i in range(1, 13)]:
        item = q12.get(q_key)
        if not item:
            continue
        with st.expander(f"**{item['title']}**", expanded=(q_key in ["Q1", "Q6", "Q12"])):
            st.dataframe(pd.DataFrame(item["result"]), width="stretch", hide_index=True)
            st.code(item["sql"], language="sql")

# ======================================================================
# TAB 5: HALO, FORECAST & AI JUDGMENT
# ======================================================================
with tab_bonus:
    st.subheader("Bonus 1: Do Night Users Order More During the Day? (Halo Check)")
    h = ar["halo_analysis"]
    hc1, hc2, hc3, hc4 = st.columns(4)
    hc1.metric("Naive Post Day Diff", f"{h['naive_comparison']['post_day_diff']['diff']:+.3f}", f"p={h['naive_comparison']['post_day_diff']['p_value']:.3f}")
    hc2.metric("Pre-Launch Selection Diff", f"{h['pre_launch_selection_check']['pre_day_diff']['diff']:+.3f}", f"p={h['pre_launch_selection_check']['pre_day_diff']['p_value']:.3f}")
    hc3.metric("DiD Within-User Change", f"{h['did_within_user_change']['did_result']['diff']:+.3f}", f"p={h['did_within_user_change']['did_result']['p_value']:.3f}")
    hc4.metric("Experiment ITT Day Orders", f"{h['experimental_itt_day_orders']['diff']:+.3f}", f"p={h['experimental_itt_day_orders']['p_value']:.3f}")
    st.dataframe(pd.DataFrame(h["stratified_by_pre_orders"]), width="stretch", hide_index=True)
    st.caption("Verdict: **No measurable daytime halo effect.** Night adoption is ~21–22% across every pre-launch activity bucket, and neither DiD nor experimental ITT finds incremental daytime orders.")

    st.divider()
    st.subheader("Bonus 2: 4-Week Night Demand Forecast (Weeks 17–20)")
    fc = ar["forecast"]
    f1, f2, f3 = st.columns(3)
    f1.metric("Forecast 4-Wk Total", f"{fc['forecast_4wk_total_orders']:,} orders", f"{fc['forecast_avg_daily_orders']}/day")
    f2.metric("Backtest MAPE (W15–16)", f"{fc['backtest_mape_pct']:.2f}%", f"RMSE {fc['backtest_rmse_orders']} orders/day")
    f3.metric("Daily Linear Trend", f"{fc['trend_orders_per_day']:+.2f} / day", "Gentle post-novelty cool-down")

    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=daily_hist["order_date_ist"], y=daily_hist["night_orders"], mode="lines+markers", name="Actual (W9–W16)", line=dict(color=PALETTE["Night"])))
    fig_fc.add_trace(go.Scatter(x=daily_fcst["order_date_ist"], y=daily_fcst["ci_high"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig_fc.add_trace(go.Scatter(x=daily_fcst["order_date_ist"], y=daily_fcst["ci_low"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(14,165,233,0.18)", name="95% Prediction Interval"))
    fig_fc.add_trace(go.Scatter(x=daily_fcst["order_date_ist"], y=daily_fcst["forecast_orders"], mode="lines", name="Forecast (W17–W20)", line=dict(color=PALETTE["Day"], width=3, dash="dash")))
    fig_fc.update_layout(height=360, yaxis_title="Daily Night Orders", xaxis_title="Date (IST)", margin=dict(l=10, r=10, t=15, b=10))
    st.plotly_chart(fig_fc, width="stretch")
    st.dataframe(pd.DataFrame(fc["by_city"]), width="stretch", hide_index=True)

    st.divider()
    st.subheader("M7: AI Judgment — Where AI Helped, How We Verified, & Where It Was Wrong")
    st.markdown(
        """
        - **Where AI helped:** Accelerated schema profiling across 340,249 rows, generated clean SQL CTE templates for store-night allocation and Welch t-tests, scaffolded the interactive Streamlit layout, and automated report/PDF generation.
        - **How we checked it:** Every metric from Python was cross-verified via standalone executable SQL queries in `sql/02_12_questions.sql` against `data/zippto.db`; asserted zero unmatched refunds, zero FK orphans, exact funnel reconciliation (`340,249 → 316,981`), and SRM/balance checks before trusting any A/B lift.
        - **Where AI was wrong (caught & fixed):**
          1. **Naive `df.drop_duplicates()` missed 2,569 duplicate orders:** Only `1,133` rows were byte-for-byte identical. The other `2,569` were duplicate `order_id` pairs ingested once via `app` (IST, messy city spelling) and once via `legacy_pos` (UTC, clean city spelling). Deduplicating *before* normalizing city + timezone under-reported duplicates by 69% (`1,133` vs true `3,702`).
          2. **Early funnel count mismatch (30 rows):** Our first audit log counted cancelled orders *before* removing `is_test == True` rows (`8,691` instead of `8,661`), causing a 30-row gap in the reconciliation table. Caught by automated row-sum validation and fixed in `scripts/build_pipeline.py`.
          3. **Refund row timestamp bucketing trap:** Joining refunds by `created_at` instead of base `order_id` shifts them `+6 hours` into hours `04:00–05:00` (appearing to be day orders when they belonged to night orders!). We enforced strict `base_order_id` attribution.
        """
    )

# ======================================================================
# TAB 6: ASK THE DATA (BONUS CHAT — ZERO API KEY REQUIRED)
# ======================================================================
with tab_chat:
    st.subheader("💬 Ask the Data (Live Analytics Assistant)")
    st.caption("Powered by a fast, deterministic NL→SQL/Pandas engine over the cleaned dataset — works publicly with zero API keys or login!")

    quick_qs = [
        "Night CM per order by city",
        "Compare free delivery vs control",
        "Which store loses the most at night?",
        "Week 16 vs Week 9 experiment lift",
        "Refund rate by city and period",
        "On-time % by hour band",
        "Forecast for next 4 weeks",
        "Data quality summary",
    ]
    qcols = st.columns(4)
    clicked_q = None
    for idx, qq in enumerate(quick_qs):
        if qcols[idx % 4].button(qq, width="stretch", key=f"qq_{idx}"):
            clicked_q = qq

    def answer_question(prompt: str):
        p = prompt.lower()
        post_all = deliv[deliv["is_post_launch"] == 1]
        post_n = post_all[post_all["is_night"] == 1]

        if any(k in p for k in ["store", "worst store", "best store"]):
            df_out = store_ue[["store_id", "city", "night_orders", "orders_per_night", "breakeven_orders_per_night", "cm_per_order", "cm_total"]].round(2)
            fig = px.bar(df_out, x="store_id", y="cm_per_order", color="city", title="Night CM / Order by Store")
            worst = df_out.iloc[0]
            return (
                f"**{worst['store_id']} ({worst['city']})** loses the most at **₹{worst['cm_per_order']:.2f}/order** "
                f"(total **{fmt_inr(worst['cm_total'])}** at {worst['orders_per_night']:.1f} orders/night vs {worst['breakeven_orders_per_night']:.1f} breakeven).",
                df_out,
                fig,
            )
        if any(k in p for k in ["week 16", "week 9", "novelty", "decay", "trend"]):
            w9 = weekly_nov.iloc[0]
            w16 = weekly_nov.iloc[-1]
            fig = px.line(weekly_nov, x="week_label", y="lift_pct", markers=True, title="Weekly Experiment Lift Decay (%)")
            fig.add_hline(y=0, line_dash="dash", line_color="#EF4444")
            return (
                f"Free-delivery lift dropped from **+{w9['lift_pct']:.1f}% in Week 9** (p={w9['p_value']:.1e}) "
                f"to **{w16['lift_pct']:+.2f}% in Week 16** (p={w16['p_value']:.3f}) — a slope of **{ar['experiment']['novelty_trend']['slope_pp_per_week']} pp/week** (R²={ar['experiment']['novelty_trend']['r_squared']:.3f}).",
                weekly_nov[["week_label", "treat_opu", "ctrl_opu", "lift_pct", "p_value"]].round(4),
                fig,
            )
        if any(k in p for k in ["free delivery", "control", "experiment", "a/b", "ab test", "lift"]):
            e = ar["experiment"]
            df_out = pd.DataFrame(
                [
                    {"Metric": "Orders / assigned user", "Free Del": e["night_orders_per_user"]["treatment_mean"], "Control": e["night_orders_per_user"]["control_mean"], "Lift %": e["night_orders_per_user"]["rel_lift_pct"], "p-value": e["night_orders_per_user"]["p_value"]},
                    {"Metric": "Conversion %", "Free Del": e["night_conversion"]["treatment_rate_pct"], "Control": e["night_conversion"]["control_rate_pct"], "Lift %": e["night_conversion"]["rel_lift_pct"], "p-value": e["night_conversion"]["p_value"]},
                    {"Metric": "AOV (₹)", "Free Del": e["night_aov_gmv"]["treatment_mean"], "Control": e["night_aov_gmv"]["control_mean"], "Lift %": e["night_aov_gmv"]["rel_lift_pct"], "p-value": e["night_aov_gmv"]["p_value"]},
                    {"Metric": "CM pre-store / order (₹)", "Free Del": e["night_cm_before_store_per_order"]["treatment_mean"], "Control": e["night_cm_before_store_per_order"]["control_mean"], "Lift %": e["night_cm_before_store_per_order"]["rel_lift_pct"], "p-value": e["night_cm_before_store_per_order"]["p_value"]},
                    {"Metric": "CM pre-store / user (₹)", "Free Del": e["night_cm_before_store_per_user"]["treatment_mean"], "Control": e["night_cm_before_store_per_user"]["control_mean"], "Lift %": e["night_cm_before_store_per_user"]["rel_lift_pct"], "p-value": e["night_cm_before_store_per_user"]["p_value"]},
                ]
            )
            return (
                f"Pooled lift is **+{e['night_orders_per_user']['rel_lift_pct']:.2f}%** (p={e['night_orders_per_user']['p_value']:.2e}), "
                f"but **AOV is flat (+₹0.99, p=0.71)**, **conversion is flat (+0.35pp, p=0.38)**, and **CM/order plunges −39.9% (₹61.99 → ₹37.26)** — losing **₹129.20 per incremental order** before fading to 0% in Week 16.",
                df_out,
                None,
            )
        if any(k in p for k in ["refund"]):
            r_df = post_all.groupby(["city", "is_night"], as_index=False).agg(orders=("order_id", "count"), gmv=("gmv", "sum"), refund_gmv=("refund_amount", "sum"), refund_orders=("has_refund", "sum"))
            r_df["Period"] = r_df["is_night"].map({1: "Night", 0: "Day"})
            r_df["refund_gmv_pct"] = (100 * r_df["refund_gmv"] / r_df["gmv"]).round(2)
            r_df["refund_order_pct"] = (100 * r_df["refund_orders"] / r_df["orders"]).round(2)
            fig = px.bar(r_df, x="city", y="refund_gmv_pct", color="Period", barmode="group", title="Refund GMV Rate (%) by City & Period")
            return ("Overall post-launch refund GMV rate is **2.72% at night** vs **1.81% during the day** (order incidence 4.62% vs 2.99%).", r_df[["city", "Period", "orders", "refund_gmv_pct", "refund_order_pct"]], fig)
        if any(k in p for k in ["on-time", "on time", "sla", "late", "delivery time"]):
            hb_df = pd.DataFrame(ar["unit_economics"]["hour_band"])[["hour_band", "orders", "avg_promised", "avg_delivered", "on_time_pct"]].round(2)
            fig = px.bar(hb_df, x="hour_band", y="on_time_pct", text="on_time_pct", title="On-Time % by Hour Band")
            return ("Night achieves **80.31%** on-time vs **66.58%** day — solely because night promises **15 min** (avg 12.51m) vs day's **10 min** (avg 9.12m).", hb_df, fig)
        if any(k in p for k in ["forecast", "next 4", "predict", "demand"]):
            fc = ar["forecast"]
            df_out = pd.DataFrame(fc["by_city"])
            fig = px.line(daily_fcst, x="order_date_ist", y="forecast_orders", title="4-Week Night Order Forecast (W17–W20)")
            return (
                f"Projected next 4 weeks (Nov 23–Dec 20): **{fc['forecast_4wk_total_orders']:,} night orders** ({fc['forecast_avg_daily_orders']}/day), backtest MAPE **{fc['backtest_mape_pct']:.2f}%**.",
                df_out,
                fig,
            )
        if any(k in p for k in ["quality", "clean", "duplicate", "utc", "test"]):
            df_out = pd.DataFrame([{"Metric": k, "Value": v} for k, v in dq.items() if k != "city_variant_counts"])
            return (
                f"Raw rows: **{dq['raw_rows']:,}** → removed **{dq['duplicate_order_id_rows_removed']:,} duplicate order_id rows** (1,133 exact + 2,569 cross-system), **{dq['dedup_test_rows_removed']:,} unique test orders**, linked **{dq['dedup_refund_rows_linked']:,} refund rows**, excluded **{dq['cancelled_rows_excluded']:,} cancelled** → **{dq['clean_delivered_orders']:,} clean delivered orders**. UTC raw rows: **{dq['utc_raw_rows']:,}**.",
                df_out,
                None,
            )
        if any(k in p for k in ["city", "cm", "margin", "profit", "loss", "night"]):
            cn_df = pd.DataFrame(ar["unit_economics"]["city_period"])
            cn_n = cn_df[cn_df["is_night"] == 1][["city", "orders", "orders_per_store_night", "breakeven_orders_per_store_night", "cm_before_store_per_order", "store_per_order", "cm_per_order", "cm_total"]].round(2)
            fig = px.bar(cn_n, x="city", y="cm_per_order", text="cm_per_order", color=cn_n["cm_per_order"].apply(lambda x: "Loss" if x < 0 else "Profit"), color_discrete_map={"Loss": PALETTE["Loss"], "Profit": PALETTE["Profit"]}, title="Night CM / Order by City (incl. Store Cost)")
            fig.update_traces(texttemplate="₹%{text:.2f}", textposition="outside")
            return (
                "All 4 cities are currently negative on average night CM/order — **Hyderabad (−₹52.14)** is worst, followed by **Gurugram (−₹50.65)**, **Mumbai (−₹9.41)**, and **Bengaluru (−₹1.77)**. Note: BLR+MUM flip profitable once free delivery ends!",
                cn_n,
                fig,
            )
        # Fallback: show executive summary
        return (
            "I can answer questions about **unit economics / CM by city**, **store performance**, **free delivery experiment & novelty decay**, **refund rates**, **on-time SLA**, **4-week forecast**, and **data quality**. Try one of the quick buttons above!",
            pd.DataFrame(ar["unit_economics"]["scenarios"]),
            None,
        )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    user_q = st.chat_input("Ask anything about Zippto Night Owl data...")
    active_q = clicked_q or user_q
    if active_q:
        ans_text, ans_df, ans_fig = answer_question(active_q)
        st.session_state.messages.append({"q": active_q, "text": ans_text, "df": ans_df, "fig": ans_fig})

    for msg in reversed(st.session_state.messages[-6:]):
        with st.chat_message("user"):
            st.write(msg["q"])
        with st.chat_message("assistant"):
            st.markdown(msg["text"])
            if msg["fig"] is not None:
                st.plotly_chart(msg["fig"], width="stretch")
            if msg["df"] is not None:
                st.dataframe(msg["df"], width="stretch", hide_index=True)
