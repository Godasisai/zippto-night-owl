import json
from pathlib import Path
import pandas as pd
import numpy as np

DATA_DIR = Path(r"c:\Users\hp\Downloads\1797833337810-zippto_night_owl_v1.1 (1)")

orders = pd.read_csv(DATA_DIR / "orders.csv", dtype={"order_id": str, "customer_id": str, "store_id": str, "rider_id": str, "city": str, "created_at": str, "source_system": str, "status": str, "promo_code": str}, keep_default_na=True)
customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")
exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
cost_rider = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")
with open(DATA_DIR / "cost_sheet.json") as f:
    cost_sheet = json.load(f)

print("=" * 70)
print("1. SHAPES & COLUMNS")
print("=" * 70)
for name, df in [("orders", orders), ("customers", customers), ("stores", stores), ("riders", riders), ("experiment_assignment", exp), ("cost_rider_by_hour", cost_rider)]:
    print(f"{name}: {df.shape} | cols={list(df.columns)}")
print("cost_sheet:", cost_sheet)

print("\n" + "=" * 70)
print("2. NULLS IN ALL TABLES")
print("=" * 70)
for name, df in [("orders", orders), ("customers", customers), ("stores", stores), ("riders", riders), ("experiment_assignment", exp)]:
    nulls = df.isna().sum()
    nulls = nulls[nulls > 0]
    print(f"{name} nulls:\n{nulls.to_dict() if len(nulls) else 'None'}")

print("\n" + "=" * 70)
print("3. ORDERS: EXACT DUPLICATES & DUPLICATE order_id")
print("=" * 70)
print(f"Total raw rows: {len(orders)}")
print(f"Exact duplicate rows (keep='first'): {orders.duplicated(keep='first').sum()}")
print(f"Duplicate order_id rows (keep='first'): {orders.duplicated(subset=['order_id'], keep='first').sum()}")
dup_ids = orders[orders.duplicated(subset=['order_id'], keep=False)].sort_values('order_id')
print(f"Total rows involved in duplicate order_id: {len(dup_ids)}")
print(f"Unique duplicated order_ids: {dup_ids['order_id'].nunique()}")
if len(dup_ids) > 0:
    print("Status breakdown of duplicated order_ids:")
    print(dup_ids['status'].value_counts(dropna=False).to_dict())
    exact_vs_id = orders.duplicated(subset=['order_id'], keep='first').sum() - orders.duplicated(keep='first').sum()
    print(f"Non-exact duplicate order_ids (same order_id, different columns): {exact_vs_id}")
    if exact_vs_id > 0:
        non_exact = dup_ids[~dup_ids.duplicated(keep=False)]
        print("Sample non-exact duplicate order_ids:")
        print(non_exact.head(10).to_string())
    # Also check duplicates after excluding is_test or checking order_id patterns
    print("Duplicate rows by is_test:")
    print(orders[orders.duplicated(subset=['order_id'], keep='first')]['is_test'].value_counts(dropna=False).to_dict())
    print("Duplicate rows by source_system:")
    print(orders[orders.duplicated(subset=['order_id'], keep='first')]['source_system'].value_counts(dropna=False).to_dict())

# Also check near-duplicates (same customer, store, gmv, created_at)
near_dup = orders.duplicated(subset=['customer_id', 'store_id', 'created_at', 'gmv', 'status'], keep='first').sum()
print(f"Duplicate on (customer_id, store_id, created_at, gmv, status): {near_dup}")

print("\n" + "=" * 70)
print("4. ORDERS: STATUS, SOURCE_SYSTEM, is_test, PROMO_CODE")
print("=" * 70)
print("status:", orders['status'].value_counts(dropna=False).to_dict())
print("source_system:", orders['source_system'].value_counts(dropna=False).to_dict())
print("is_test dtype:", orders['is_test'].dtype, "| values:", orders['is_test'].value_counts(dropna=False).to_dict())
print("promo_code:", orders['promo_code'].value_counts(dropna=False).to_dict())

print("\nCross-tab status x is_test:")
print(pd.crosstab(orders['status'].fillna('NULL'), orders['is_test'].astype(str), margins=True))

print("\n" + "=" * 70)
print("5. TEST ORDERS DEEP CHECK")
print("=" * 70)
print("is_test == True count:", (orders['is_test'] == True).sum())
print("is_test == True unique order_ids:", orders[orders['is_test'] == True]['order_id'].nunique())
print("is_test == True customer_ids sample:", orders[orders['is_test'] == True]['customer_id'].value_counts().head(10).to_dict())
print("Any order_id containing TEST/test:", orders['order_id'].str.contains('test', case=False, na=False).sum())
print("Any customer_id containing TEST/test:", orders['customer_id'].str.contains('test', case=False, na=False).sum())
print("Customers NOT in customers.csv:", (~orders['customer_id'].isin(customers['customer_id'])).sum())
missing_cust = orders[~orders['customer_id'].isin(customers['customer_id'])]
if len(missing_cust) > 0:
    print("Missing customers breakdown:", missing_cust['customer_id'].value_counts().head(10).to_dict())
    print("Missing customers is_test:", missing_cust['is_test'].value_counts(dropna=False).to_dict())
print("Any customer_id in orders with is_test==True also having is_test==False?:")
test_custs = set(orders[orders['is_test'] == True]['customer_id'])
print("Overlap count:", orders[(orders['customer_id'].isin(test_custs)) & (orders['is_test'] == False)].shape[0])

print("\n" + "=" * 70)
print("6. CITY SPELLINGS")
print("=" * 70)
print("orders['city'] value counts (raw repr):")
for val, cnt in orders['city'].value_counts(dropna=False).items():
    print(f"  {repr(val)}: {cnt}")
print("customers['city']:", customers['city'].value_counts(dropna=False).to_dict())
print("stores['city']:", stores['city'].value_counts(dropna=False).to_dict())
print("riders['city']:", riders['city'].value_counts(dropna=False).to_dict())

# Check city mismatch between orders.city (cleaned) and stores.city
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai", "mum": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram", "ggn": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
orders['city_clean'] = orders['city'].astype(str).str.strip().str.lower().map(city_map)
print("Unmapped cities:", orders[orders['city_clean'].isna()]['city'].value_counts(dropna=False).to_dict())
m_store = orders.merge(stores[['store_id', 'city']].rename(columns={'city': 'store_city'}), on='store_id', how='left')
print("Orders with unknown store_id:", m_store['store_city'].isna().sum())
print("Orders where city_clean != store_city:", (m_store['city_clean'] != m_store['store_city']).sum())
m_cust = orders.merge(customers[['customer_id', 'city']].rename(columns={'city': 'cust_city'}), on='customer_id', how='left')
print("Orders where cust_city is not null and city_clean != cust_city:", ((m_cust['cust_city'].notna()) & (m_cust['city_clean'] != m_cust['cust_city'])).sum())
m_rider = orders.merge(riders[['rider_id', 'city']].rename(columns={'city': 'rider_city'}), on='rider_id', how='left')
print("Orders with unknown rider_id:", m_rider['rider_city'].isna().sum())
print("Orders where city_clean != rider_city:", (m_rider['city_clean'] != m_rider['rider_city']).sum())

print("\n" + "=" * 70)
print("7. TIMESTAMPS & TIMEZONES (source_system)")
print("=" * 70)
has_z = orders['created_at'].str.endswith('Z', na=False)
has_t = orders['created_at'].str.contains('T', na=False)
has_plus = orders['created_at'].str.contains(r'\+', na=False)
print(pd.crosstab(orders['source_system'].fillna('NULL'), has_z, rownames=['source_system'], colnames=['ends_with_Z']))
print("has_T counts:", has_t.value_counts().to_dict())
print("has_plus counts:", has_plus.value_counts().to_dict())
for src in orders['source_system'].unique():
    sub = orders[orders['source_system'] == src]['created_at']
    print(f"source_system={src} sample:", sub.head(3).tolist())
    print(f"  min={sub.min()} | max={sub.max()}")

print("Unique raw timestamp patterns (replaced digits with 0):")
patterns = orders['created_at'].str.replace(r'\d', '0', regex=True).value_counts()
print(patterns.to_dict())

# Parse timestamps properly
dt_utc_raw = pd.to_datetime(orders.loc[has_z, 'created_at'], utc=True)
dt_utc_to_ist = dt_utc_raw.dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
dt_ist_raw = pd.to_datetime(orders.loc[~has_z, 'created_at'])
orders['ts_ist'] = pd.NaT
orders.loc[has_z, 'ts_ist'] = dt_utc_to_ist
orders.loc[~has_z, 'ts_ist'] = dt_ist_raw
print(f"Null after parsing ts_ist: {orders['ts_ist'].isna().sum()}")
print(f"ts_ist min: {orders['ts_ist'].min()} | max: {orders['ts_ist'].max()}")

# Compare naive UTC hour vs IST hour for legacy_pos rows
naive_utc_hour = dt_utc_raw.dt.hour
true_ist_hour = dt_utc_to_ist.dt.hour
was_night_naive = naive_utc_hour.isin([0, 1, 2, 3])
is_night_true = true_ist_hour.isin([0, 1, 2, 3])
print(f"legacy_pos rows misclassified as night if treated as IST: {(was_night_naive & ~is_night_true).sum()}")
print(f"legacy_pos rows missed as night if treated as IST: {(~was_night_naive & is_night_true).sum()}")
print(f"Total legacy_pos rows whose night/day flag flips: {(was_night_naive != is_night_true).sum()}")

# Check hour distribution for app vs legacy_pos after UTC->IST conversion!
print("\nHour distribution (source_system vs true IST hour, post-launch 2026-09-28):")
post = orders[orders['ts_ist'] >= '2026-09-28']
print(pd.crosstab(post['ts_ist'].dt.hour, post['source_system']))

print("\n" + "=" * 70)
print("8. REFUNDS ANALYSIS")
print("=" * 70)
refunds = orders[orders['status'] == 'REFUNDED']
print(f"Total REFUNDED rows (raw): {len(refunds)}")
print(f"REFUNDED unique order_ids: {refunds['order_id'].nunique()}")
print(f"REFUNDED ending with -R: {refunds['order_id'].str.endswith('-R').sum()}")
print(f"REFUNDED gmv stats:\n{refunds['gmv'].describe()}")
print(f"REFUNDED discount values: {refunds['discount'].value_counts().head(5).to_dict()}")
print(f"REFUNDED delivery_fee values: {refunds['delivery_fee'].value_counts().head(5).to_dict()}")
print(f"REFUNDED is_test: {refunds['is_test'].value_counts(dropna=False).to_dict()}")
print(f"REFUNDED source_system: {refunds['source_system'].value_counts(dropna=False).to_dict()}")
print("Sample REFUNDED rows:")
print(refunds.head(5).to_string())

# Check base order_id linkage for refunds
dedup = orders.drop_duplicates(subset=['order_id'], keep='first').copy()
dedup_ref = dedup[dedup['status'] == 'REFUNDED'].copy()
dedup_ref['base_order_id'] = dedup_ref['order_id'].str.replace(r'-R$', '', regex=True)
base_orders = dedup[dedup['status'] != 'REFUNDED'][['order_id', 'status', 'gmv', 'discount', 'delivery_fee', 'is_test', 'ts_ist', 'city_clean']]
ref_merged = dedup_ref.merge(base_orders, left_on='base_order_id', right_on='order_id', suffixes=('_ref', '_orig'), how='left')
print(f"Refunds matched to base order: {ref_merged['order_id_orig'].notna().sum()} / {len(ref_merged)}")
print("Matched base order status:", ref_merged['status_orig'].value_counts(dropna=False).to_dict())
print("Matched base order is_test:", ref_merged['is_test_orig'].value_counts(dropna=False).to_dict())
diff_gmv = (ref_merged['gmv_ref'].abs() - ref_merged['gmv_orig']).describe()
print("abs(refund_gmv) - orig_gmv:\n", diff_gmv)
print("Full vs partial refunds (abs(ref) == orig within 0.01):", ((ref_merged['gmv_ref'].abs() - ref_merged['gmv_orig']).abs() < 0.01).value_counts().to_dict())
print("Refund timestamp minus orig timestamp (hours) describe:\n", ((ref_merged['ts_ist_ref'] - ref_merged['ts_ist_orig']).dt.total_seconds() / 3600).describe())

print("\n" + "=" * 70)
print("9. NUMERIC DISTRIBUTIONS & OUTLIERS (NON-REFUND)")
print("=" * 70)
non_ref = dedup[dedup['status'] != 'REFUNDED']
for col in ['gmv', 'discount', 'delivery_fee', 'promised_minutes', 'delivered_minutes']:
    print(f"\n{col}:")
    print(non_ref[col].describe(percentiles=[0.001, 0.01, 0.5, 0.99, 0.999]))
print("\nAny negative or zero GMV in non-REFUNDED?:", (non_ref['gmv'] <= 0).sum())
print("Any discount > gmv?:", (non_ref['discount'] > non_ref['gmv']).sum())
print("delivery_fee unique values:", sorted(non_ref['delivery_fee'].dropna().unique().tolist()))
print("promised_minutes unique values:", sorted(non_ref['promised_minutes'].dropna().unique().tolist()))
print("Any negative delivered_minutes?:", (non_ref['delivered_minutes'] < 0).sum())
print("Any delivered_minutes null in DELIVERED?:", non_ref[non_ref['status'] == 'DELIVERED']['delivered_minutes'].isna().sum())
print("Any delivered_minutes not null in CANCELLED?:", non_ref[non_ref['status'] == 'CANCELLED']['delivered_minutes'].notna().sum())

print("\n" + "=" * 70)
print("10. CUSTOMERS & EXPERIMENT ASSIGNMENT INTEGRITY")
print("=" * 70)
print(f"customers rows: {len(customers)} | unique customer_id: {customers['customer_id'].nunique()}")
print(f"exp rows: {len(exp)} | unique customer_id: {exp['customer_id'].nunique()}")
print("exp groups:", exp['experiment_group'].value_counts(dropna=False).to_dict())
print("exp assigned_at:", exp['assigned_at'].value_counts(dropna=False).to_dict())
print("customers signup_date min/max:", customers['signup_date'].min(), customers['signup_date'].max())
print("Non-test orders missing from exp:", (~orders[orders['is_test'] == False]['customer_id'].isin(exp['customer_id'])).sum())
print("Non-test delivered orders missing from exp:", (~non_ref[(non_ref['is_test'] == False) & (non_ref['status'] == 'DELIVERED')]['customer_id'].isin(exp['customer_id'])).sum())

print("\n" + "=" * 70)
print("11. STORES & NIGHT ENABLED")
print("=" * 70)
print(stores.groupby(['city', 'night_enabled']).size().unstack(fill_value=0))
# Check if non-night-enabled stores have night orders
post_del = non_ref[(non_ref['is_test'] == False) & (non_ref['status'] == 'DELIVERED') & (non_ref['ts_ist'] >= '2026-09-28')].merge(stores[['store_id', 'night_enabled']], on='store_id')
post_del['is_night'] = post_del['ts_ist'].dt.hour.isin([0, 1, 2, 3])
print("\nPost-launch delivered orders by is_night x night_enabled:")
print(pd.crosstab(post_del['is_night'], post_del['night_enabled'], margins=True))
print("\nPre-launch delivered orders by is_night x night_enabled:")
pre_del = non_ref[(non_ref['is_test'] == False) & (non_ref['status'] == 'DELIVERED') & (non_ref['ts_ist'] < '2026-09-28')].merge(stores[['store_id', 'night_enabled']], on='store_id')
pre_del['is_night'] = pre_del['ts_ist'].dt.hour.isin([0, 1, 2, 3])
print(pd.crosstab(pre_del['is_night'], pre_del['night_enabled'], margins=True))

print("\n" + "=" * 70)
print("12. DATE RANGE & WEEKS")
print("=" * 70)
all_del = non_ref[(non_ref['is_test'] == False) & (non_ref['status'] == 'DELIVERED')].copy()
all_del['date'] = all_del['ts_ist'].dt.date
print(f"Min date: {all_del['date'].min()} ({all_del['ts_ist'].min()})")
print(f"Max date: {all_del['date'].max()} ({all_del['ts_ist'].max()})")
print(f"Unique dates: {all_del['date'].nunique()}")
post_dates = sorted(all_del[all_del['ts_ist'] >= '2026-09-28']['date'].unique())
print(f"Post-launch dates count: {len(post_dates)} | first={post_dates[0]} | last={post_dates[-1]}")
print("Weekly order counts (weeks from 2026-08-03):")
all_del['week_num'] = ((all_del['ts_ist'] - pd.Timestamp('2026-08-03')).dt.days // 7) + 1
all_del['is_night'] = all_del['ts_ist'].dt.hour.isin([0, 1, 2, 3])
print(pd.crosstab(all_del['week_num'], all_del['is_night'], margins=True))
