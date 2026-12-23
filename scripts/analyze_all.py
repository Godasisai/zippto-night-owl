"""
Zippto Night Owl - Deep Analytics Engine
Computes:
  - M2: Unit economics waterfall by hour band, city, store, and experiment group + profitability scenarios
  - M4: Full A/B experiment readout (SRM, covariate balance, CIs, p-values, HTE, novelty effect)
  - Bonus 1: Halo / cannibalization (Do night users order more during the day? Naive vs DiD vs ITT)
  - Bonus 2: 4-week night demand forecast (Weeks 17-20) with backtest & prediction intervals
Saves structured results to data/processed/analysis_results.json and CSVs for dashboard & report.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"

STORE_NIGHT_COST = 2300.0
PACKAGING = 7.0
GM_RATE = 0.22


def welch_diff(a: np.ndarray, b: np.ndarray):
    """Return mean_a, mean_b, diff (a-b), ci_lo, ci_hi, t_stat, p_val, rel_lift_pct."""
    ma, mb = float(np.mean(a)), float(np.mean(b))
    va, vb = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    na, nb = len(a), len(b)
    se = np.sqrt(va / na + vb / nb)
    diff = ma - mb
    # Welch-Satterthwaite df
    df_num = (va / na + vb / nb) ** 2
    df_den = (va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1)
    df = df_num / df_den if df_den > 0 else na + nb - 2
    t_crit = stats.t.ppf(0.975, df)
    t_stat, p_val = stats.ttest_ind(a, b, equal_var=False)
    rel_lift = (diff / mb * 100.0) if mb != 0 else np.nan
    return {
        "treatment_mean": round(ma, 5),
        "control_mean": round(mb, 5),
        "diff": round(diff, 5),
        "se": round(float(se), 5),
        "ci_low": round(float(diff - t_crit * se), 5),
        "ci_high": round(float(diff + t_crit * se), 5),
        "t_stat": round(float(t_stat), 4),
        "p_value": float(p_val),
        "rel_lift_pct": round(float(rel_lift), 3) if pd.notna(rel_lift) else None,
        "rel_ci_low_pct": round(float((diff - t_crit * se) / mb * 100.0), 3) if mb != 0 else None,
        "rel_ci_high_pct": round(float((diff + t_crit * se) / mb * 100.0), 3) if mb != 0 else None,
    }


def prop_ztest(k_t, n_t, k_c, n_c):
    pt, pc = k_t / n_t, k_c / n_c
    p_pool = (k_t + k_c) / (n_t + n_c)
    se_pool = np.sqrt(p_pool * (1 - p_pool) * (1 / n_t + 1 / n_c))
    z = (pt - pc) / se_pool
    p_val = 2 * (1 - stats.norm.cdf(abs(z)))
    se_unpool = np.sqrt(pt * (1 - pt) / n_t + pc * (1 - pc) / n_c)
    diff = pt - pc
    return {
        "treatment_rate_pct": round(pt * 100, 3),
        "control_rate_pct": round(pc * 100, 3),
        "diff_pp": round(diff * 100, 3),
        "ci_low_pp": round((diff - 1.96 * se_unpool) * 100, 3),
        "ci_high_pp": round((diff + 1.96 * se_unpool) * 100, 3),
        "z_stat": round(float(z), 4),
        "p_value": float(p_val),
        "rel_lift_pct": round((pt / pc - 1) * 100, 3),
    }


def main():
    deliv = pd.read_parquet(PROC / "clean_delivered_orders.parquet")
    sn = pd.read_parquet(PROC / "store_nights.parquet")
    cust = pd.read_parquet(PROC / "customers.parquet")
    exp = pd.read_parquet(PROC / "experiment_assignment.parquet")
    stores = pd.read_parquet(PROC / "stores.parquet")

    post = deliv[deliv["is_post_launch"] == 1].copy()
    pre = deliv[deliv["is_post_launch"] == 0].copy()
    post_night = post[post["is_night"] == 1].copy()
    post_day = post[post["is_night"] == 0].copy()

    total_night_store_cost = float(sn["store_night_cost"].sum())

    # ==================================================================
    # M2: UNIT ECONOMICS
    # ==================================================================
    # 1) Hour band summary
    hb_order = [
        "Night (00-04)",
        "Morning (06-12)",
        "Afternoon (12-17)",
        "Evening Peak (17-22)",
        "Late Evening (22-24)",
    ]
    hb = (
        post.groupby("hour_band", as_index=False)
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            refund_amount=("refund_amount", "sum"),
            on_time_orders=("on_time", "sum"),
            refund_orders=("has_refund", "sum"),
            avg_promised=("promised_minutes", "mean"),
            avg_delivered=("delivered_minutes", "mean"),
        )
    )
    hb["night_store_cost"] = np.where(hb["hour_band"] == "Night (00-04)", total_night_store_cost, 0.0)
    hb["aov_gmv"] = hb["gmv"] / hb["orders"]
    hb["discount_per_order"] = hb["discount"] / hb["orders"]
    hb["gross_profit_goods_per_order"] = (hb["net_revenue"] - hb["delivery_fee"]) / hb["orders"]
    hb["delivery_fee_per_order"] = hb["delivery_fee"] / hb["orders"]
    hb["net_rev_per_order"] = hb["net_revenue"] / hb["orders"]
    hb["rider_per_order"] = hb["rider_cost"] / hb["orders"]
    hb["pkg_per_order"] = hb["packaging_cost"] / hb["orders"]
    hb["store_per_order"] = hb["night_store_cost"] / hb["orders"]
    hb["cm_before_store_per_order"] = (hb["net_revenue"] - hb["rider_cost"] - hb["packaging_cost"]) / hb["orders"]
    hb["cm_total"] = hb["net_revenue"] - hb["rider_cost"] - hb["packaging_cost"] - hb["night_store_cost"]
    hb["cm_per_order"] = hb["cm_total"] / hb["orders"]
    hb["cm_ref_adj_22_per_order"] = (hb["cm_total"] - GM_RATE * hb["refund_amount"]) / hb["orders"]
    hb["cm_ref_full_per_order"] = (hb["cm_total"] - hb["refund_amount"]) / hb["orders"]
    hb["on_time_pct"] = 100.0 * hb["on_time_orders"] / hb["orders"]
    hb["refund_gmv_pct"] = 100.0 * hb["refund_amount"] / hb["gmv"]
    hb["_sort"] = hb["hour_band"].apply(lambda x: hb_order.index(x) if x in hb_order else 99)
    hb = hb.sort_values("_sort").drop(columns=["_sort"]).reset_index(drop=True)

    # 2) Exact city x night/day summary
    cn = (
        post.groupby(["city", "is_night"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            refund_amount=("refund_amount", "sum"),
            on_time_orders=("on_time", "sum"),
        )
    )
    sn_city = sn.groupby("city", as_index=False).agg(
        store_nights=("store_night_cost", "count"),
        night_store_cost=("store_night_cost", "sum"),
        empty_store_nights=("is_empty", "sum"),
    )
    cn = cn.merge(sn_city, on="city", how="left")
    cn["night_store_cost"] = np.where(cn["is_night"] == 1, cn["night_store_cost"], 0.0)
    cn["store_nights"] = np.where(cn["is_night"] == 1, cn["store_nights"], 0)
    cn["cm_before_store_per_order"] = (cn["net_revenue"] - cn["rider_cost"] - cn["packaging_cost"]) / cn["orders"]
    cn["store_per_order"] = cn["night_store_cost"] / cn["orders"]
    cn["cm_total"] = cn["net_revenue"] - cn["rider_cost"] - cn["packaging_cost"] - cn["night_store_cost"]
    cn["cm_per_order"] = cn["cm_total"] / cn["orders"]
    cn["aov_gmv"] = cn["gmv"] / cn["orders"]
    cn["net_rev_per_order"] = cn["net_revenue"] / cn["orders"]
    cn["orders_per_store_night"] = np.where(cn["store_nights"] > 0, cn["orders"] / cn["store_nights"], np.nan)
    cn["breakeven_orders_per_store_night"] = np.where(
        cn["is_night"] == 1, STORE_NIGHT_COST / cn["cm_before_store_per_order"], np.nan
    )
    cn["on_time_pct"] = 100.0 * cn["on_time_orders"] / cn["orders"]
    cn["refund_gmv_pct"] = 100.0 * cn["refund_amount"] / cn["gmv"]
    cn = cn.sort_values(["is_night", "cm_per_order"], ascending=[False, True]).reset_index(drop=True)

    # 3) Store-level night economics
    store_econ = (
        sn.groupby(["city", "store_id"], as_index=False)
        .agg(
            nights=("order_date_ist", "count"),
            empty_nights=("is_empty", "sum"),
            night_orders=("night_orders", "sum"),
            gmv=("gmv", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            rider_cost=("rider_cost", "sum"),
            store_cost=("store_night_cost", "sum"),
            refund_amount=("refund_amount", "sum"),
        )
    )
    store_econ["net_revenue"] = GM_RATE * (store_econ["gmv"] - store_econ["discount"]) + store_econ["delivery_fee"]
    store_econ["packaging_cost"] = PACKAGING * store_econ["night_orders"]
    store_econ["cm_before_store"] = store_econ["net_revenue"] - store_econ["rider_cost"] - store_econ["packaging_cost"]
    store_econ["cm_total"] = store_econ["cm_before_store"] - store_econ["store_cost"]
    store_econ["orders_per_night"] = store_econ["night_orders"] / store_econ["nights"]
    store_econ["cm_before_store_per_order"] = store_econ["cm_before_store"] / store_econ["night_orders"]
    store_econ["cm_per_order"] = store_econ["cm_total"] / store_econ["night_orders"]
    store_econ["breakeven_orders_per_night"] = STORE_NIGHT_COST / store_econ["cm_before_store_per_order"]
    store_econ["pct_of_breakeven"] = 100.0 * store_econ["orders_per_night"] / store_econ["breakeven_orders_per_night"]
    store_econ = store_econ.sort_values("cm_per_order").reset_index(drop=True)

    # 4) Promo code & fee impact on night CM before store cost
    night_by_grp = (
        post_night.groupby("experiment_group", as_index=False)
        .agg(
            orders=("order_id", "count"),
            aov_gmv=("gmv", "mean"),
            avg_discount=("discount", "mean"),
            avg_fee=("delivery_fee", "mean"),
            avg_net_rev=("net_revenue", "mean"),
            avg_rider=("rider_cost_per_order", "mean"),
            avg_cm_before_store=("cm_before_store", "mean"),
            total_cm_before_store=("cm_before_store", "sum"),
            refund_gmv_pct=("refund_amount", lambda s: 0.0),
        )
    )
    for idx, row in night_by_grp.iterrows():
        sub = post_night[post_night["experiment_group"] == row["experiment_group"]]
        night_by_grp.loc[idx, "refund_gmv_pct"] = 100.0 * sub["refund_amount"].sum() / sub["gmv"].sum()
        night_by_grp.loc[idx, "breakeven_orders_per_store_night"] = STORE_NIGHT_COST / row["avg_cm_before_store"]

    # 5) City x Experiment Group night CM before store cost & counterfactual scenarios
    city_exp_night = (
        post_night.groupby(["city", "experiment_group"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            aov_gmv=("gmv", "mean"),
            avg_fee=("delivery_fee", "mean"),
            avg_discount=("discount", "mean"),
            avg_cm_before_store=("cm_before_store", "mean"),
            total_cm_before_store=("cm_before_store", "sum"),
        )
    )

    # Scenario modelling (8-week post-launch period, 56 nights)
    # Using control-arm order rate (charge ₹25 fee) extrapolated to 100% of users:
    ctrl_rate_per_user = {}
    ctrl_cm_before_store_per_order = {}
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        n_assigned_ctrl = len(cust.merge(exp, on="customer_id").query("city == @city and experiment_group == 'control'"))
        n_assigned_all = len(cust.query("city == @city"))
        sub_c = post_night[(post_night["city"] == city) & (post_night["experiment_group"] == "control")]
        ctrl_rate_per_user[city] = len(sub_c) / n_assigned_ctrl
        ctrl_cm_before_store_per_order[city] = float(sub_c["cm_before_store"].mean())

    n_all_by_city = cust["city"].value_counts().to_dict()
    status_quo_cm = float(cn[cn["is_night"] == 1]["cm_total"].sum())

    # Scenario A: End free delivery everywhere (all users pay ₹25), keep all 16 stores
    scen_a_orders = sum(ctrl_rate_per_user[c] * n_all_by_city[c] for c in n_all_by_city)
    scen_a_cm = sum(ctrl_rate_per_user[c] * n_all_by_city[c] * ctrl_cm_before_store_per_order[c] for c in n_all_by_city) - total_night_store_cost

    # Scenario B: End free delivery + pause Gurugram & Hyderabad nights (keep only Bengaluru & Mumbai = 8 stores)
    keep_bm = ["Bengaluru", "Mumbai"]
    scen_b_orders = sum(ctrl_rate_per_user[c] * n_all_by_city[c] for c in keep_bm)
    scen_b_store_cost = 8 * 56 * STORE_NIGHT_COST
    scen_b_cm = sum(ctrl_rate_per_user[c] * n_all_by_city[c] * ctrl_cm_before_store_per_order[c] for c in keep_bm) - scen_b_store_cost

    # Scenario C: End free delivery + keep 4 stores in BLR & MUM, consolidate GUR & HYD from 4->2 stores (assume 85% demand retained)
    scen_c_orders = scen_b_orders + 0.85 * sum(ctrl_rate_per_user[c] * n_all_by_city[c] for c in ["Gurugram", "Hyderabad"])
    scen_c_store_cost = (4 + 4 + 2 + 2) * 56 * STORE_NIGHT_COST
    scen_c_cm = (
        sum(ctrl_rate_per_user[c] * n_all_by_city[c] * ctrl_cm_before_store_per_order[c] for c in keep_bm)
        + 0.85 * sum(ctrl_rate_per_user[c] * n_all_by_city[c] * ctrl_cm_before_store_per_order[c] for c in ["Gurugram", "Hyderabad"])
        - scen_c_store_cost
    )

    # Scenario D: End free delivery + raise ₹25 fee to ₹35 in BLR & MUM, pause GUR & HYD (assume -5% demand elasticity)
    scen_d_orders = 0.95 * scen_b_orders
    scen_d_cm = sum(0.95 * ctrl_rate_per_user[c] * n_all_by_city[c] * (ctrl_cm_before_store_per_order[c] + 10.0) for c in keep_bm) - scen_b_store_cost

    scenarios = [
        {"scenario": "Status Quo (50% free del, 16 stores)", "orders_8wk": int(len(post_night)), "store_cost_8wk": round(total_night_store_cost, 2), "cm_8wk_inr": round(status_quo_cm, 2), "cm_per_order_inr": round(status_quo_cm / len(post_night), 2)},
        {"scenario": "A: End Free Delivery (₹25 fee, 16 stores)", "orders_8wk": int(round(scen_a_orders)), "store_cost_8wk": round(total_night_store_cost, 2), "cm_8wk_inr": round(scen_a_cm, 2), "cm_per_order_inr": round(scen_a_cm / scen_a_orders, 2)},
        {"scenario": "B: Recommended — ₹25 fee, BLR+MUM only (8 stores)", "orders_8wk": int(round(scen_b_orders)), "store_cost_8wk": round(scen_b_store_cost, 2), "cm_8wk_inr": round(scen_b_cm, 2), "cm_per_order_inr": round(scen_b_cm / scen_b_orders, 2)},
        {"scenario": "C: ₹25 fee, BLR+MUM (4 each) + GUR+HYD (2 each, 85% vol)", "orders_8wk": int(round(scen_c_orders)), "store_cost_8wk": round(scen_c_store_cost, 2), "cm_8wk_inr": round(scen_c_cm, 2), "cm_per_order_inr": round(scen_c_cm / scen_c_orders, 2)},
        {"scenario": "D: ₹35 fee, BLR+MUM only (95% vol elasticity)", "orders_8wk": int(round(scen_d_orders)), "store_cost_8wk": round(scen_b_store_cost, 2), "cm_8wk_inr": round(scen_d_cm, 2), "cm_per_order_inr": round(scen_d_cm / scen_d_orders, 2)},
    ]

    # Save night promo breakdown
    promo_night = (
        post_night.groupby(["promo_code", "experiment_group"], as_index=False)
        .agg(orders=("order_id", "count"), aov_gmv=("gmv", "mean"), avg_discount=("discount", "mean"), avg_cm_before_store=("cm_before_store", "mean"))
    )

    # ==================================================================
    # M4: EXPERIMENT READOUT (COMPLETE STATISTICAL ANALYSIS)
    # ==================================================================
    users = cust.merge(exp, on="customer_id", how="inner")
    users["signup_date"] = pd.to_datetime(users["signup_date"])
    users["tenure_days"] = (pd.Timestamp("2026-09-28") - users["signup_date"]).dt.days

    # SRM test
    n_treat = int((users["experiment_group"] == "free_delivery").sum())
    n_ctrl = int((users["experiment_group"] == "control").sum())
    srm_chi2, srm_p = stats.chisquare([n_treat, n_ctrl], [len(users) / 2, len(users) / 2])

    # Pre-launch aggregates (Weeks 1-8)
    pre_u = pre.groupby("customer_id", as_index=False).agg(
        pre_orders=("order_id", "count"),
        pre_gmv=("gmv", "sum"),
    )
    # Post-launch night aggregates
    pn_u = post_night.groupby("customer_id", as_index=False).agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_fee=("delivery_fee", "sum"),
        night_net_rev=("net_revenue", "sum"),
        night_cm_before_store=("cm_before_store", "sum"),
        night_refund=("refund_amount", "sum"),
    )
    # Post-launch day aggregates
    pd_u = post_day.groupby("customer_id", as_index=False).agg(
        day_orders=("order_id", "count"),
        day_gmv=("gmv", "sum"),
        day_cm=("cm_before_store", "sum"),
    )
    u = users.merge(pre_u, on="customer_id", how="left").merge(pn_u, on="customer_id", how="left").merge(pd_u, on="customer_id", how="left")
    for c in ["pre_orders", "pre_gmv", "night_orders", "night_gmv", "night_fee", "night_net_rev", "night_cm_before_store", "night_refund", "day_orders", "day_gmv", "day_cm"]:
        u[c] = u[c].fillna(0.0)
    u["converted_night"] = (u["night_orders"] > 0).astype(int)
    u["total_post_orders"] = u["night_orders"] + u["day_orders"]
    u["total_post_cm_before_store"] = u["night_cm_before_store"] + u["day_cm"]
    u["delta_day_orders"] = u["day_orders"] - u["pre_orders"]

    ut = u[u["experiment_group"] == "free_delivery"]
    uc = u[u["experiment_group"] == "control"]

    # Covariate balance
    city_ct = pd.crosstab(u["city"], u["experiment_group"])
    city_chi2, city_p, _, _ = stats.chi2_contingency(city_ct)
    balance = {
        "pre_orders_per_user": welch_diff(ut["pre_orders"].values, uc["pre_orders"].values),
        "pre_gmv_per_user": welch_diff(ut["pre_gmv"].values, uc["pre_gmv"].values),
        "tenure_days": welch_diff(ut["tenure_days"].values, uc["tenure_days"].values),
        "city_chi2": round(float(city_chi2), 4),
        "city_p_value": float(city_p),
        "city_distribution": city_ct.to_dict(),
    }

    # Order-level AOV & CM before store cost & refund rate
    ot = post_night[post_night["experiment_group"] == "free_delivery"]
    oc = post_night[post_night["experiment_group"] == "control"]

    # Frequency among converters
    ut_conv = ut[ut["night_orders"] > 0]
    uc_conv = uc[uc["night_orders"] > 0]

    # Mann-Whitney U robustness test on night_orders per user
    mw_stat, mw_p = stats.mannwhitneyu(ut["night_orders"].values, uc["night_orders"].values, alternative="two-sided")

    # Refund order rate z-test
    ref_z = prop_ztest(int(ot["has_refund"].sum()), len(ot), int(oc["has_refund"].sum()), len(oc))

    # Incremental CM before store cost check
    inc_orders = len(ot) - len(oc) * (n_treat / n_ctrl)
    inc_cm_before_store_total = ot["cm_before_store"].sum() - oc["cm_before_store"].sum() * (n_treat / n_ctrl)

    # Repeat rate (>=2 night orders among night converters)
    rep_z = prop_ztest(int((ut_conv["night_orders"] >= 2).sum()), len(ut_conv), int((uc_conv["night_orders"] >= 2).sum()), len(uc_conv))

    exp_outcomes = {
        "srm": {
            "free_delivery_n": n_treat,
            "control_n": n_ctrl,
            "free_delivery_pct": round(100 * n_treat / (n_treat + n_ctrl), 3),
            "chi2": round(float(srm_chi2), 4),
            "p_value": float(srm_p),
            "passed": bool(srm_p >= 0.01),
        },
        "balance": balance,
        "night_orders_per_user": welch_diff(ut["night_orders"].values, uc["night_orders"].values),
        "night_orders_mann_whitney_p": float(mw_p),
        "night_conversion": prop_ztest(int(ut["converted_night"].sum()), len(ut), int(uc["converted_night"].sum()), len(uc)),
        "night_repeat_rate_among_converters": rep_z,
        "night_freq_among_converters": welch_diff(ut_conv["night_orders"].values, uc_conv["night_orders"].values),
        "night_aov_gmv": welch_diff(ot["gmv"].values, oc["gmv"].values),
        "night_cm_before_store_per_order": welch_diff(ot["cm_before_store"].values, oc["cm_before_store"].values),
        "night_cm_before_store_per_user": welch_diff(ut["night_cm_before_store"].values, uc["night_cm_before_store"].values),
        "night_refund_order_rate": ref_z,
        "night_gmv_per_user": welch_diff(ut["night_gmv"].values, uc["night_gmv"].values),
        "day_orders_per_user_post": welch_diff(ut["day_orders"].values, uc["day_orders"].values),
        "day_cm_per_user_post": welch_diff(ut["day_cm"].values, uc["day_cm"].values),
        "total_orders_per_user_post": welch_diff(ut["total_post_orders"].values, uc["total_post_orders"].values),
        "total_cm_before_store_per_user_post": welch_diff(ut["total_post_cm_before_store"].values, uc["total_post_cm_before_store"].values),
        "incremental_orders_vs_scaled_control": round(float(inc_orders), 1),
        "incremental_cm_before_store_inr": round(float(inc_cm_before_store_total), 2),
        "incremental_cm_per_incremental_order_inr": round(float(inc_cm_before_store_total / inc_orders), 2),
    }

    # Weekly Novelty Effect (Weeks 9 to 16)
    weekly_rows = []
    for w in range(9, 17):
        pw = post_night[post_night["week_num"] == w]
        t_cnt = pw[pw["experiment_group"] == "free_delivery"].groupby("customer_id").size().reindex(ut["customer_id"], fill_value=0).values
        c_cnt = pw[pw["experiment_group"] == "control"].groupby("customer_id").size().reindex(uc["customer_id"], fill_value=0).values
        res = welch_diff(t_cnt, c_cnt)
        # Also weekly orders/user CM before store
        t_cm = pw[pw["experiment_group"] == "free_delivery"]["cm_before_store"].mean()
        c_cm = pw[pw["experiment_group"] == "control"]["cm_before_store"].mean()
        weekly_rows.append({
            "week_num": w,
            "week_label": f"W{w}",
            "treat_orders": int(t_cnt.sum()),
            "ctrl_orders": int(c_cnt.sum()),
            "treat_opu": res["treatment_mean"],
            "ctrl_opu": res["control_mean"],
            "diff_opu": res["diff"],
            "lift_pct": res["rel_lift_pct"],
            "ci_low_pct": res["rel_ci_low_pct"],
            "ci_high_pct": res["rel_ci_high_pct"],
            "p_value": res["p_value"],
            "treat_cm_before_store": round(float(t_cm), 2),
            "ctrl_cm_before_store": round(float(c_cm), 2),
        })
    weekly_novelty = pd.DataFrame(weekly_rows)
    slope, intercept, r_val, p_trend, std_err = stats.linregress(weekly_novelty["week_num"], weekly_novelty["lift_pct"])
    exp_outcomes["novelty_trend"] = {
        "slope_pp_per_week": round(float(slope), 3),
        "r_squared": round(float(r_val ** 2), 4),
        "p_value": float(p_trend),
        "w9_w10_avg_lift_pct": round(float(weekly_novelty[weekly_novelty["week_num"].isin([9, 10])]["lift_pct"].mean()), 2),
        "w15_w16_avg_lift_pct": round(float(weekly_novelty[weekly_novelty["week_num"].isin([15, 16])]["lift_pct"].mean()), 2),
    }

    # Heterogeneous Treatment Effects by City
    hte_city = []
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        ut_c = ut[ut["city"] == city]
        uc_c = uc[uc["city"] == city]
        res = welch_diff(ut_c["night_orders"].values, uc_c["night_orders"].values)
        cm_res = welch_diff(ut_c["night_cm_before_store"].values, uc_c["night_cm_before_store"].values)
        hte_city.append({
            "city": city,
            "n_treat": len(ut_c),
            "n_ctrl": len(uc_c),
            "treat_opu": res["treatment_mean"],
            "ctrl_opu": res["control_mean"],
            "lift_pct": res["rel_lift_pct"],
            "ci_low_pct": res["rel_ci_low_pct"],
            "ci_high_pct": res["rel_ci_high_pct"],
            "p_value": res["p_value"],
            "cm_diff_per_user": cm_res["diff"],
            "cm_p_value": cm_res["p_value"],
        })

    # ==================================================================
    # BONUS 1: DO NIGHT USERS ORDER MORE DURING THE DAY TOO? (Halo vs Selection Bias)
    # ==================================================================
    night_yes = u[u["converted_night"] == 1]
    night_no = u[u["converted_night"] == 0]
    halo = {
        "naive_comparison": {
            "night_users_n": len(night_yes),
            "non_night_users_n": len(night_no),
            "night_users_post_day_orders": round(float(night_yes["day_orders"].mean()), 4),
            "non_night_users_post_day_orders": round(float(night_no["day_orders"].mean()), 4),
            "post_day_diff": welch_diff(night_yes["day_orders"].values, night_no["day_orders"].values),
        },
        "pre_launch_selection_check": {
            "night_users_pre_day_orders": round(float(night_yes["pre_orders"].mean()), 4),
            "non_night_users_pre_day_orders": round(float(night_no["pre_orders"].mean()), 4),
            "pre_day_diff": welch_diff(night_yes["pre_orders"].values, night_no["pre_orders"].values),
        },
        "did_within_user_change": {
            "night_users_delta_day": round(float(night_yes["delta_day_orders"].mean()), 4),
            "non_night_users_delta_day": round(float(night_no["delta_day_orders"].mean()), 4),
            "did_result": welch_diff(night_yes["delta_day_orders"].values, night_no["delta_day_orders"].values),
        },
        "experimental_itt_day_orders": welch_diff(ut["day_orders"].values, uc["day_orders"].values),
        "experimental_itt_delta_day": welch_diff(ut["delta_day_orders"].values, uc["delta_day_orders"].values),
    }

    # Stratified check by pre-launch activity bucket (0, 1-2, 3-5, 6+)
    u["pre_bucket"] = pd.cut(u["pre_orders"], bins=[-1, 0, 2, 5, 100], labels=["0", "1-2", "3-5", "6+"])
    halo_strat = []
    for b in ["0", "1-2", "3-5", "6+"]:
        sb = u[u["pre_bucket"] == b]
        ny = sb[sb["converted_night"] == 1]
        nn = sb[sb["converted_night"] == 0]
        if len(ny) > 5 and len(nn) > 5:
            halo_strat.append({
                "pre_bucket": str(b),
                "night_users": len(ny),
                "non_night_users": len(nn),
                "night_pct": round(100.0 * len(ny) / len(sb), 2),
                "post_day_night_users": round(float(ny["day_orders"].mean()), 3),
                "post_day_non_night_users": round(float(nn["day_orders"].mean()), 3),
                "delta_night_users": round(float(ny["delta_day_orders"].mean()), 3),
                "delta_non_night_users": round(float(nn["delta_day_orders"].mean()), 3),
                "diff_delta": round(float(ny["delta_day_orders"].mean() - nn["delta_day_orders"].mean()), 3),
            })
    halo["stratified_by_pre_orders"] = halo_strat

    # ==================================================================
    # BONUS 2: 4-WEEK NIGHT DEMAND FORECAST (Weeks 17-20: Nov 23 - Dec 20, 2026)
    # ==================================================================
    daily = (
        post_night.groupby("order_date_ist", as_index=False)
        .agg(night_orders=("order_id", "count"), gmv=("gmv", "sum"))
        .sort_values("order_date_ist")
        .reset_index(drop=True)
    )
    daily["date"] = pd.to_datetime(daily["order_date_ist"])
    daily["t"] = np.arange(len(daily), dtype=float)
    daily["dow"] = daily["date"].dt.dayofweek

    def fit_predict_ols_seasonal(train_df, pred_df):
        X_tr = np.column_stack([
            np.ones(len(train_df)),
            train_df["t"].values,
            pd.get_dummies(train_df["dow"], drop_first=True).reindex(columns=range(1, 7), fill_value=0).astype(float).values,
        ])
        y_tr = train_df["night_orders"].values.astype(float)
        beta, _, _, _ = np.linalg.lstsq(X_tr, y_tr, rcond=None)
        resid = y_tr - X_tr @ beta
        sigma = np.sqrt(np.sum(resid ** 2) / (len(train_df) - X_tr.shape[1]))

        X_pr = np.column_stack([
            np.ones(len(pred_df)),
            pred_df["t"].values,
            pd.get_dummies(pred_df["dow"], drop_first=True).reindex(columns=range(1, 7), fill_value=0).astype(float).values,
        ])
        yhat = X_pr @ beta
        xtx_inv = np.linalg.inv(X_tr.T @ X_tr)
        se_pred = sigma * np.sqrt(1 + np.sum((X_pr @ xtx_inv) * X_pr, axis=1))
        return yhat, yhat - 1.96 * se_pred, yhat + 1.96 * se_pred, beta, resid

    # Backtest: train first 42 days (Weeks 9-14), validate last 14 days (Weeks 15-16)
    tr_bt, te_bt = daily.iloc[:42].copy(), daily.iloc[42:].copy()
    bt_pred, bt_lo, bt_hi, _, _ = fit_predict_ols_seasonal(tr_bt, te_bt)
    mape = float(np.mean(np.abs(te_bt["night_orders"].values - bt_pred) / te_bt["night_orders"].values) * 100)
    rmse = float(np.sqrt(np.mean((te_bt["night_orders"].values - bt_pred) ** 2)))

    # Full fit on 56 days -> forecast next 28 days (2026-11-23 to 2026-12-20)
    future_dates = pd.date_range("2026-11-23", "2026-12-20", freq="D")
    fut = pd.DataFrame({
        "order_date_ist": future_dates.strftime("%Y-%m-%d"),
        "date": future_dates,
        "t": np.arange(len(daily), len(daily) + 28, dtype=float),
        "dow": future_dates.dayofweek,
    })
    f_pred, f_lo, f_hi, beta_full, resid_full = fit_predict_ols_seasonal(daily, fut)
    fut["forecast_orders"] = np.round(f_pred, 1)
    fut["ci_low"] = np.round(np.maximum(0, f_lo), 1)
    fut["ci_high"] = np.round(f_hi, 1)
    fut["week_num"] = ((fut["date"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1

    # Also forecast by city using OLS seasonal per city
    city_forecasts = []
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        dc = (
            post_night[post_night["city"] == city]
            .groupby("order_date_ist", as_index=False)
            .agg(night_orders=("order_id", "count"))
            .sort_values("order_date_ist")
            .reset_index(drop=True)
        )
        dc["date"] = pd.to_datetime(dc["order_date_ist"])
        dc["t"] = np.arange(len(dc), dtype=float)
        dc["dow"] = dc["date"].dt.dayofweek
        cf_pred, cf_lo, cf_hi, _, _ = fit_predict_ols_seasonal(dc, fut[["t", "dow"]])
        city_forecasts.append({
            "city": city,
            "hist_avg_daily": round(float(dc["night_orders"].mean()), 1),
            "forecast_4wk_total": int(round(float(np.sum(cf_pred)))),
            "forecast_avg_daily": round(float(np.mean(cf_pred)), 1),
            "forecast_orders_per_store_night": round(float(np.mean(cf_pred) / 4.0), 1),
            "ci_low_4wk_approx": int(round(float(np.sum(cf_lo)))),
            "ci_high_4wk_approx": int(round(float(np.sum(cf_hi)))),
        })

    # Weekly forecast summary
    wf = fut.groupby("week_num", as_index=False).agg(
        orders=("forecast_orders", "sum"),
        ci_low=("ci_low", "sum"),
        ci_high=("ci_high", "sum"),
    )
    forecast_summary = {
        "model": "OLS with Linear Trend + Day-of-Week Seasonality (trained on 56 post-launch days)",
        "trend_orders_per_day": round(float(beta_full[1]), 3),
        "backtest_train_days": 42,
        "backtest_test_days": 14,
        "backtest_mape_pct": round(mape, 2),
        "backtest_rmse_orders": round(rmse, 2),
        "forecast_4wk_total_orders": int(round(float(fut["forecast_orders"].sum()))),
        "forecast_avg_daily_orders": round(float(fut["forecast_orders"].mean()), 1),
        "forecast_4wk_weekly": wf.to_dict(orient="records"),
        "by_city": city_forecasts,
    }

    # Check Day-of-week pattern for night orders
    dow_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    dow_night = daily.groupby("dow", as_index=False).agg(avg_orders=("night_orders", "mean"))
    dow_night["day_name"] = dow_night["dow"].apply(lambda d: dow_names[int(d)])

    # Check On-time SLA & Night vs Day Hourly Curve
    hourly = (
        post.groupby("hour_ist", as_index=False)
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            on_time_orders=("on_time", "sum"),
            avg_promised=("promised_minutes", "mean"),
            avg_delivered=("delivered_minutes", "mean"),
        )
    )
    hourly["on_time_pct"] = 100.0 * hourly["on_time_orders"] / hourly["orders"]
    hourly["cm_before_store_per_order"] = (hourly["net_revenue"] - hourly["rider_cost"] - hourly["packaging_cost"]) / hourly["orders"]

    # Export CSVs & JSON
    hb.to_csv(PROC / "ue_hour_band.csv", index=False)
    cn.to_csv(PROC / "ue_city_period.csv", index=False)
    store_econ.to_csv(PROC / "ue_store_night.csv", index=False)
    weekly_novelty.to_csv(PROC / "exp_weekly_novelty.csv", index=False)
    pd.DataFrame(hte_city).to_csv(PROC / "exp_hte_city.csv", index=False)
    daily.to_csv(PROC / "night_daily_history.csv", index=False)
    fut.to_csv(PROC / "night_daily_forecast.csv", index=False)
    hourly.to_csv(PROC / "hourly_metrics.csv", index=False)

    results = {
        "unit_economics": {
            "hour_band": hb.to_dict(orient="records"),
            "city_period": cn.to_dict(orient="records"),
            "store_night": store_econ.to_dict(orient="records"),
            "night_by_experiment_group": night_by_grp.to_dict(orient="records"),
            "city_exp_night": city_exp_night.to_dict(orient="records"),
            "promo_night": promo_night.to_dict(orient="records"),
            "scenarios": scenarios,
            "dow_night": dow_night.to_dict(orient="records"),
        },
        "experiment": exp_outcomes,
        "weekly_novelty": weekly_novelty.to_dict(orient="records"),
        "hte_city": hte_city,
        "halo_analysis": halo,
        "forecast": forecast_summary,
    }
    with open(PROC / "analysis_results.json", "w") as f:
        json.dump(results, f, indent=2)

    # Print key highlights to stdout
    print("=" * 70)
    print("KEY ANALYTICS HIGHLIGHTS")
    print("=" * 70)
    print("\n1. HOUR BAND UNIT ECONOMICS:")
    print(hb[["hour_band", "orders", "aov_gmv", "net_rev_per_order", "rider_per_order", "store_per_order", "cm_before_store_per_order", "cm_per_order", "on_time_pct"]].to_string(index=False))

    print("\n2. NIGHT CITY UNIT ECONOMICS:")
    print(cn[cn["is_night"] == 1][["city", "orders", "orders_per_store_night", "breakeven_orders_per_store_night", "cm_before_store_per_order", "store_per_order", "cm_per_order", "cm_total"]].to_string(index=False))

    print("\n3. NIGHT BY EXPERIMENT GROUP:")
    print(night_by_grp[["experiment_group", "orders", "aov_gmv", "avg_fee", "avg_cm_before_store", "breakeven_orders_per_store_night", "refund_gmv_pct"]].to_string(index=False))

    print("\n4. SCENARIO MODELING (8-WEEK POST-LAUNCH):")
    print(pd.DataFrame(scenarios).to_string(index=False))

    print("\n5. EXPERIMENT READOUT:")
    print(f"  SRM: treat={n_treat}, ctrl={n_ctrl}, chi2={srm_chi2:.4f}, p={srm_p:.4f} (passed={srm_p>=0.01})")
    for k in ["night_orders_per_user", "night_freq_among_converters", "night_aov_gmv", "night_cm_before_store_per_order", "night_cm_before_store_per_user", "day_orders_per_user_post", "total_cm_before_store_per_user_post"]:
        v = exp_outcomes[k]
        print(f"  {k}: T={v['treatment_mean']} C={v['control_mean']} diff={v['diff']} [{v['ci_low']}, {v['ci_high']}] lift={v['rel_lift_pct']}% p={v['p_value']:.4g}")
    print(f"  night_conversion: T={exp_outcomes['night_conversion']['treatment_rate_pct']}% C={exp_outcomes['night_conversion']['control_rate_pct']}% diff={exp_outcomes['night_conversion']['diff_pp']}pp p={exp_outcomes['night_conversion']['p_value']:.4g}")
    print(f"  night_repeat_rate_among_converters: T={rep_z['treatment_rate_pct']}% C={rep_z['control_rate_pct']}% diff={rep_z['diff_pp']}pp p={rep_z['p_value']:.4g}")
    print(f"  incremental_cm_before_store: INR {inc_cm_before_store_total:,.2f} across {inc_orders:,.1f} inc orders = INR {inc_cm_before_store_total/inc_orders:,.2f}/inc order")
    print(f"  novelty trend: {exp_outcomes['novelty_trend']}")
    print("\n  WEEKLY NOVELTY:")
    print(weekly_novelty[["week_label", "treat_opu", "ctrl_opu", "lift_pct", "ci_low_pct", "ci_high_pct", "p_value"]].to_string(index=False))

    print("\n  HTE BY CITY:")
    print(pd.DataFrame(hte_city)[["city", "treat_opu", "ctrl_opu", "lift_pct", "p_value", "cm_diff_per_user", "cm_p_value"]].to_string(index=False))

    print("\n6. HALO / SELECTION BIAS:")
    print("  Naive post day diff:", halo["naive_comparison"]["post_day_diff"])
    print("  Pre-launch day diff:", halo["pre_launch_selection_check"]["pre_day_diff"])
    print("  DiD within-user change:", halo["did_within_user_change"]["did_result"])
    print("  Experimental ITT day orders:", halo["experimental_itt_day_orders"])
    print("  Stratified by pre-launch orders:")
    print(pd.DataFrame(halo_strat).to_string(index=False))

    print("\n7. 4-WEEK FORECAST:")
    print(json.dumps(forecast_summary, indent=2))
    print("\nDOW Night Avg:")
    print(dow_night.to_string(index=False))


if __name__ == "__main__":
    main()
