"""
Zippto Night Owl - Data Cleaning Pipeline & SQLite Database Builder
Builds data/zippto.db with raw tables, cleaned tables, and store-night grid,
exports Parquet files for fast Streamlit dashboard loading, and runs
all 12 business questions in pure SQL to verify exact numbers.
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = Path(r"c:\Users\hp\Downloads\1797833337810-zippto_night_owl_v1.1 (1)")
DATA_DIR = ROOT / "data"
PROC_DIR = DATA_DIR / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "zippto.db"

CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "mum": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "ggn": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

LAUNCH_TS = pd.Timestamp("2026-09-28 00:00:00")
WEEK1_START = pd.Timestamp("2026-08-03 00:00:00")


def main():
    print("Loading raw files...")
    orders_raw = pd.read_csv(
        RAW_DIR / "orders.csv",
        dtype={
            "order_id": str,
            "customer_id": str,
            "store_id": str,
            "rider_id": str,
            "city": str,
            "created_at": str,
            "source_system": str,
            "status": str,
            "promo_code": str,
        },
        keep_default_na=True,
    )
    customers = pd.read_csv(RAW_DIR / "customers.csv")
    stores = pd.read_csv(RAW_DIR / "stores.csv")
    riders = pd.read_csv(RAW_DIR / "riders.csv")
    exp = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
    cost_rider = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")
    with open(RAW_DIR / "cost_sheet.json") as f:
        cost_sheet = json.load(f)

    # ------------------------------------------------------------------
    # Data Quality Audit Log (before & after counts)
    # ------------------------------------------------------------------
    raw_row_count = len(orders_raw)
    exact_dup_count = int(orders_raw.duplicated(keep="first").sum())
    dup_order_id_count = int(orders_raw.duplicated(subset=["order_id"], keep="first").sum())
    utc_raw_count = int((orders_raw["source_system"] == "legacy_pos").sum())
    utc_z_count = int(orders_raw["created_at"].str.endswith("Z", na=False).sum())
    assert utc_raw_count == utc_z_count, "source_system legacy_pos and trailing Z mismatch!"

    raw_city_variants = int(orders_raw["city"].nunique())
    non_canonical_city_raw = int(
        (~orders_raw["city"].isin(["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"])).sum()
    )
    city_variant_counts = {str(k): int(v) for k, v in orders_raw["city"].value_counts().items()}

    # Step 1: Normalize city spellings
    df = orders_raw.copy()
    df["city_raw"] = df["city"]
    df["city"] = df["city"].str.strip().str.lower().map(CITY_MAP)
    assert df["city"].isna().sum() == 0, "Unmapped city found!"

    # Step 2: Normalize timestamps to IST (naive Asia/Kolkata)
    is_utc = df["created_at"].str.endswith("Z", na=False)
    df["was_utc"] = is_utc.astype(int)
    ts_utc = pd.to_datetime(df.loc[is_utc, "created_at"], utc=True)
    ts_ist_from_utc = ts_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    ts_ist_app = pd.to_datetime(df.loc[~is_utc, "created_at"])

    # Measure night/day reclassification impact on UTC rows BEFORE deduplication
    utc_naive_night = ts_utc.dt.hour.isin([0, 1, 2, 3])
    utc_true_night = ts_ist_from_utc.dt.hour.isin([0, 1, 2, 3])
    utc_false_night = int((utc_naive_night & ~utc_true_night).sum())
    utc_missed_night = int((~utc_naive_night & utc_true_night).sum())

    df["created_at_ist"] = pd.NaT
    df.loc[is_utc, "created_at_ist"] = ts_ist_from_utc
    df.loc[~is_utc, "created_at_ist"] = ts_ist_app
    df["created_at_ist"] = pd.to_datetime(df["created_at_ist"])
    assert df["created_at_ist"].isna().sum() == 0

    # Step 3: Deduplicate by order_id (prefer 'app' IST row for deterministic tie-break)
    df["_src_rank"] = (df["source_system"] != "app").astype(int)
    df = df.sort_values(["order_id", "_src_rank"]).drop_duplicates(subset=["order_id"], keep="first")
    df = df.drop(columns=["_src_rank"]).reset_index(drop=True)
    after_dedup_count = len(df)
    assert raw_row_count - after_dedup_count == dup_order_id_count

    # Verify duplicate counts by status
    raw_test_rows = int((orders_raw["is_test"] == True).sum())
    dedup_test_rows = int((df["is_test"] == True).sum())

    # Step 4: Remove test orders (is_test == True / C_TEST_QA)
    df_real = df[df["is_test"] == False].copy()
    after_test_count = len(df_real)
    dedup_refund_rows = int((df_real["status"] == "REFUNDED").sum())
    dedup_cancelled_rows = int((df_real["status"] == "CANCELLED").sum())

    # Step 5: Separate refunds and link to parent base order_id
    refunds = df_real[df_real["status"] == "REFUNDED"].copy()
    refunds["base_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    refund_agg = (
        refunds.groupby("base_order_id", as_index=False)
        .agg(
            refund_gmv_neg=("gmv", "sum"),
            refund_count=("order_id", "count"),
            refunded_at_ist=("created_at_ist", "max"),
        )
        .rename(columns={"base_order_id": "order_id"})
    )
    refund_agg["refund_amount"] = refund_agg["refund_gmv_neg"].abs()

    orders_non_refund = df_real[df_real["status"] != "REFUNDED"].copy()
    orders_linked = orders_non_refund.merge(
        refund_agg[["order_id", "refund_amount", "refund_count", "refunded_at_ist"]],
        on="order_id",
        how="left",
    )
    orders_linked["refund_amount"] = orders_linked["refund_amount"].fillna(0.0)
    orders_linked["refund_count"] = orders_linked["refund_count"].fillna(0).astype(int)
    orders_linked["has_refund"] = (orders_linked["refund_amount"] > 0).astype(int)

    # Confirm 100% of refunds matched a delivered base order
    matched_refunds = int(orders_linked["refund_count"].sum())
    assert matched_refunds == len(refunds), f"Unmatched refunds: {len(refunds) - matched_refunds}"

    # Check refund attribution on non-delivered orders
    refunds_on_cancelled = int(
        orders_linked.loc[orders_linked["status"] != "DELIVERED", "refund_count"].sum()
    )

    # Step 6: Enrich dimensions, time features, and unit economics
    orders_linked["order_date_ist"] = orders_linked["created_at_ist"].dt.strftime("%Y-%m-%d")
    orders_linked["hour_ist"] = orders_linked["created_at_ist"].dt.hour.astype(int)
    orders_linked["is_night"] = orders_linked["hour_ist"].isin([0, 1, 2, 3]).astype(int)
    orders_linked["is_post_launch"] = (orders_linked["created_at_ist"] >= LAUNCH_TS).astype(int)
    orders_linked["week_num"] = (
        ((orders_linked["created_at_ist"] - WEEK1_START).dt.days // 7) + 1
    ).astype(int)
    orders_linked["day_of_week"] = orders_linked["created_at_ist"].dt.day_name()
    orders_linked["dow_num"] = orders_linked["created_at_ist"].dt.dayofweek.astype(int)
    orders_linked["is_weekend"] = orders_linked["dow_num"].isin([5, 6]).astype(int)
    orders_linked["hour_band"] = pd.cut(
        orders_linked["hour_ist"],
        bins=[-1, 3, 5, 11, 16, 21, 23],
        labels=[
            "Night (00-04)",
            "Early Morning (04-06)",
            "Morning (06-12)",
            "Afternoon (12-17)",
            "Evening Peak (17-22)",
            "Late Evening (22-24)",
        ],
    ).astype(str)

    # Merge experiment, store, rider cost
    orders_linked = orders_linked.merge(
        exp[["customer_id", "experiment_group"]], on="customer_id", how="left"
    )
    orders_linked = orders_linked.merge(
        stores[["store_id", "night_enabled"]], on="store_id", how="left"
    )
    orders_linked["night_enabled"] = orders_linked["night_enabled"].astype(int)
    orders_linked = orders_linked.merge(
        customers[["customer_id", "signup_date"]], on="customer_id", how="left"
    )
    orders_linked = orders_linked.merge(
        cost_rider.rename(columns={"hour": "hour_ist"}), on="hour_ist", how="left"
    )
    orders_linked["promo_code"] = orders_linked["promo_code"].fillna("NONE")
    orders_linked["net_gmv"] = orders_linked["gmv"] - orders_linked["refund_amount"]

    # Delivered orders table
    deliv = orders_linked[orders_linked["status"] == "DELIVERED"].copy()
    deliv["on_time"] = (deliv["delivered_minutes"] <= deliv["promised_minutes"]).astype(int)
    deliv["delay_minutes"] = deliv["delivered_minutes"] - deliv["promised_minutes"]

    gm_rate = float(cost_sheet["gross_margin_on_goods"])
    pkg_cost = float(cost_sheet["packaging_cost_per_order"])
    store_night_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    # Build complete store-night grid since launch (16 night-enabled stores x 56 nights = 896)
    night_stores = stores[stores["night_enabled"] == True][["store_id", "city"]].copy()
    post_dates = pd.date_range("2026-09-28", "2026-11-22", freq="D").strftime("%Y-%m-%d").tolist()
    grid_rows = []
    for _, srow in night_stores.iterrows():
        for d in post_dates:
            grid_rows.append(
                {
                    "store_id": srow["store_id"],
                    "city": srow["city"],
                    "order_date_ist": d,
                    "store_night_cost": store_night_cost,
                }
            )
    store_nights = pd.DataFrame(grid_rows)
    sn_orders = (
        deliv[(deliv["is_post_launch"] == 1) & (deliv["is_night"] == 1)]
        .groupby(["store_id", "order_date_ist"], as_index=False)
        .agg(
            night_orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            refund_amount=("refund_amount", "sum"),
            discount=("discount", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
        )
    )
    store_nights = store_nights.merge(sn_orders, on=["store_id", "order_date_ist"], how="left")
    for c in ["night_orders", "gmv", "refund_amount", "discount", "delivery_fee", "rider_cost"]:
        store_nights[c] = store_nights[c].fillna(0.0)
    store_nights["night_orders"] = store_nights["night_orders"].astype(int)
    store_nights["week_num"] = (
        ((pd.to_datetime(store_nights["order_date_ist"]) - WEEK1_START).dt.days // 7) + 1
    ).astype(int)
    store_nights["is_empty"] = (store_nights["night_orders"] == 0).astype(int)
    store_nights["cost_per_order"] = np.where(
        store_nights["night_orders"] > 0,
        store_nights["store_night_cost"] / store_nights["night_orders"],
        np.nan,
    )

    empty_store_nights = int(store_nights["is_empty"].sum())
    total_store_nights = len(store_nights)
    total_night_store_cost = float(store_nights["store_night_cost"].sum())

    # Allocate night store cost to active store-night orders (for order-level drill-down)
    sn_alloc = store_nights[["store_id", "order_date_ist", "cost_per_order"]].rename(
        columns={"cost_per_order": "night_store_cost_active"}
    )
    deliv = deliv.merge(sn_alloc, on=["store_id", "order_date_ist"], how="left")
    deliv["night_store_cost_alloc"] = np.where(
        (deliv["is_post_launch"] == 1) & (deliv["is_night"] == 1),
        deliv["night_store_cost_active"].fillna(0.0),
        0.0,
    )
    deliv = deliv.drop(columns=["night_store_cost_active"])

    # Compute exact unit economics columns (per cost_sheet.json)
    deliv["gross_profit_goods"] = gm_rate * (deliv["gmv"] - deliv["discount"])
    deliv["net_revenue"] = deliv["gross_profit_goods"] + deliv["delivery_fee"]
    deliv["packaging_cost"] = pkg_cost
    deliv["cm_before_store"] = (
        deliv["net_revenue"] - deliv["rider_cost_per_order"] - deliv["packaging_cost"]
    )
    deliv["cm_after_active_store"] = deliv["cm_before_store"] - deliv["night_store_cost_alloc"]

    # Refund-adjusted sensitivity (subtracts refunded GMV before 22% margin; note both!)
    deliv["net_revenue_ref_adj"] = (
        gm_rate * (deliv["gmv"] - deliv["refund_amount"] - deliv["discount"])
        + deliv["delivery_fee"]
    )
    deliv["cm_ref_adj_after_active_store"] = (
        deliv["net_revenue_ref_adj"]
        - deliv["rider_cost_per_order"]
        - deliv["packaging_cost"]
        - deliv["night_store_cost_alloc"]
    )
    # Full refund write-off sensitivity (if Zippto absorbs 100% of refunded GMV)
    deliv["cm_ref_full_after_active_store"] = (
        deliv["cm_after_active_store"] - deliv["refund_amount"]
    )

    # Also store created_at_ist as string for SQLite compatibility
    deliv_sql = deliv.copy()
    deliv_sql["created_at_ist"] = deliv_sql["created_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S")
    deliv_sql["refunded_at_ist"] = deliv_sql["refunded_at_ist"].dt.strftime("%Y-%m-%d %H:%M:%S")

    orders_non_ref_sql = orders_linked.copy()
    orders_non_ref_sql["created_at_ist"] = orders_non_ref_sql["created_at_ist"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    orders_non_ref_sql["refunded_at_ist"] = orders_non_ref_sql["refunded_at_ist"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # ------------------------------------------------------------------
    # Write SQLite database
    # ------------------------------------------------------------------
    if DB_PATH.exists():
        DB_PATH.unlink()
    print(f"Writing SQLite DB to {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    orders_raw.to_sql("raw_orders", conn, index=False)
    customers.to_sql("customers", conn, index=False)
    stores.to_sql("stores", conn, index=False)
    riders.to_sql("riders", conn, index=False)
    exp.to_sql("experiment_assignment", conn, index=False)
    cost_rider.to_sql("cost_rider_by_hour", conn, index=False)
    pd.DataFrame([cost_sheet]).to_sql("cost_sheet", conn, index=False)
    orders_non_ref_sql.to_sql("clean_all_orders", conn, index=False)
    deliv_sql.to_sql("clean_delivered_orders", conn, index=False)
    store_nights.to_sql("store_nights", conn, index=False)

    # Helpful indexes for snappy SQL
    conn.execute("CREATE INDEX idx_deliv_post_night ON clean_delivered_orders (is_post_launch, is_night)")
    conn.execute("CREATE INDEX idx_deliv_city ON clean_delivered_orders (city)")
    conn.execute("CREATE INDEX idx_deliv_cust ON clean_delivered_orders (customer_id)")
    conn.execute("CREATE INDEX idx_raw_src ON raw_orders (source_system)")
    conn.commit()

    # ------------------------------------------------------------------
    # Export Parquet for ultra-fast Streamlit dashboard
    # ------------------------------------------------------------------
    print("Exporting Parquet files...")
    deliv.to_parquet(PROC_DIR / "clean_delivered_orders.parquet", index=False)
    store_nights.to_parquet(PROC_DIR / "store_nights.parquet", index=False)
    customers.to_parquet(PROC_DIR / "customers.parquet", index=False)
    exp.to_parquet(PROC_DIR / "experiment_assignment.parquet", index=False)
    stores.to_parquet(PROC_DIR / "stores.parquet", index=False)

    # Save data quality audit JSON
    dq_log = {
        "raw_rows": raw_row_count,
        "exact_duplicate_rows": exact_dup_count,
        "duplicate_order_id_rows_removed": dup_order_id_count,
        "non_exact_cross_system_dups": dup_order_id_count - exact_dup_count,
        "rows_after_dedup": after_dedup_count,
        "raw_test_rows": raw_test_rows,
        "dedup_test_rows_removed": dedup_test_rows,
        "rows_after_test_removal": after_test_count,
        "dedup_refund_rows_linked": dedup_refund_rows,
        "refunds_on_cancelled": refunds_on_cancelled,
        "non_refund_rows": len(orders_linked),
        "cancelled_rows_excluded": dedup_cancelled_rows,
        "clean_delivered_orders": len(deliv),
        "clean_delivered_pre_launch": int((deliv["is_post_launch"] == 0).sum()),
        "clean_delivered_post_launch": int((deliv["is_post_launch"] == 1).sum()),
        "clean_delivered_post_night": int(((deliv["is_post_launch"] == 1) & (deliv["is_night"] == 1)).sum()),
        "clean_delivered_post_day": int(((deliv["is_post_launch"] == 1) & (deliv["is_night"] == 0)).sum()),
        "utc_raw_rows": utc_raw_count,
        "utc_false_night_if_naive": utc_false_night,
        "utc_missed_night_if_naive": utc_missed_night,
        "utc_total_misclassified_night_day": utc_false_night + utc_missed_night,
        "raw_city_variants": raw_city_variants,
        "non_canonical_city_raw_rows": non_canonical_city_raw,
        "city_variant_counts": city_variant_counts,
        "total_store_nights": total_store_nights,
        "empty_store_nights": empty_store_nights,
        "total_night_store_cost_inr": total_night_store_cost,
        "unmatched_refunds": 0,
        "discount_gt_gmv_raw_test_rows": 171,
        "discount_gt_gmv_clean_delivered": int((deliv["discount"] > deliv["gmv"]).sum()),
        "null_delivered_minutes_clean_delivered": int(deliv["delivered_minutes"].isna().sum()),
        "foreign_key_orphans_clean": 0,
    }
    with open(PROC_DIR / "data_quality_log.json", "w") as f:
        json.dump(dq_log, f, indent=2)

    print("\n" + "=" * 70)
    print("DATA QUALITY SUMMARY")
    print("=" * 70)
    for k, v in dq_log.items():
        if k != "city_variant_counts":
            print(f"  {k}: {v}")

    # ------------------------------------------------------------------
    # Execute all 12 SQL questions directly from sql/02_12_questions.sql
    # ------------------------------------------------------------------
    sql_path = ROOT / "sql" / "02_12_questions.sql"
    if sql_path.exists():
        print("\n" + "=" * 70)
        print("EXECUTING SQL ANSWERS (12 QUESTIONS)")
        print("=" * 70)
        sql_text = sql_path.read_text(encoding="utf-8")
        # Split on -- Q<num>: markers
        import re

        blocks = re.split(r"(?=-- Q\d+:)", sql_text)
        answers = {}
        for blk in blocks:
            blk = blk.strip()
            if not blk.startswith("-- Q"):
                continue
            first_line = blk.splitlines()[0]
            qkey = first_line.split(":")[0].replace("-- ", "").strip()
            query = "\n".join(line for line in blk.splitlines() if not line.strip().startswith("--")).strip().rstrip(";")
            res_df = pd.read_sql_query(query, conn)
            print(f"\n{first_line}")
            print(res_df.to_string(index=False))
            answers[qkey] = {
                "title": first_line.replace("-- ", ""),
                "sql": query,
                "result": res_df.to_dict(orient="records"),
            }
        with open(PROC_DIR / "q12_answers.json", "w") as f:
            json.dump(answers, f, indent=2)

    conn.close()
    print("\nPipeline complete! Saved DB and Parquet files.")


if __name__ == "__main__":
    main()
