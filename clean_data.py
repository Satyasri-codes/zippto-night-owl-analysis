import pandas as pd

# 1. Load raw orders
orders = pd.read_csv('orders.csv')
raw_count = len(orders)

# Q11: Raw rows with timestamps stamped in UTC (legacy_pos / ending with 'Z')
utc_rows_count = int(orders['created_at'].astype(str).str.endswith('Z').sum())

# 2. Convert all timestamps to IST (naive IST datetime)
# legacy_pos rows end with 'Z' (UTC) -> add 5 hours 30 minutes to get IST
is_utc = orders['created_at'].astype(str).str.endswith('Z')
dt_utc = pd.to_datetime(
    orders.loc[is_utc, 'created_at'], format='ISO8601', utc=True
)
dt_ist_from_utc = (dt_utc + pd.Timedelta(hours=5, minutes=30)).dt.tz_localize(
    None
)

dt_app = pd.to_datetime(orders.loc[~is_utc, 'created_at'], format='ISO8601')

orders['created_at_ist'] = pd.NaT
orders.loc[is_utc, 'created_at_ist'] = dt_ist_from_utc
orders.loc[~is_utc, 'created_at_ist'] = dt_app

# 3. Standardize city spellings
city_map = {
    'bengaluru': 'Bengaluru',
    'bangalore': 'Bengaluru',
    'blr': 'Bengaluru',
    'mumbai': 'Mumbai',
    'bombay': 'Mumbai',
    'gurugram': 'Gurugram',
    'gurgaon': 'Gurugram',
    'hyderabad': 'Hyderabad',
    'hyd': 'Hyderabad',
}
orders['city_clean'] = (
    orders['city'].astype(str).str.strip().str.lower().map(city_map)
)

# Verify no unmapped cities remain
assert (
    orders['city_clean'].isna().sum() == 0
), 'Unmapped city found!'

# 4. Remove duplicate order rows (preferring 'app' source if duplicated across systems)
orders = orders.sort_values(
    by=['order_id', 'source_system']
)  # 'app' comes before 'legacy_pos'
before_dedup = len(orders)
orders_dedup = orders.drop_duplicates(subset=['order_id'], keep='first').copy()
duplicates_removed = before_dedup - len(orders_dedup)

# 5. Remove test orders (is_test == True)
non_test = orders_dedup[orders_dedup['is_test'] == False].copy()
test_removed = len(orders_dedup) - len(non_test)

# 6. Separate DELIVERED orders and REFUNDED rows
delivered = non_test[non_test['status'] == 'DELIVERED'].copy()
refunds = non_test[non_test['status'] == 'REFUNDED'].copy()
cancelled = non_test[non_test['status'] == 'CANCELLED'].copy()

# Link refunds back to their original order_id (strip '-R')
refunds['orig_order_id'] = refunds['order_id'].str.replace(
    '-R$', '', regex=True
)

# Save cleaned files for Day 3 & Dashboard
delivered.to_csv('cleaned_delivered_orders.csv', index=False)
refunds.to_csv('cleaned_refunds.csv', index=False)

print('=== DAY 2 DATA CLEANING SUMMARY ===')
print(f'Total raw rows: {raw_count}')
print(f'Q11 - Raw rows stamped in UTC: {utc_rows_count}')
print(f'Q10 - Duplicate order rows removed: {duplicates_removed}')
print(f'Test rows removed (after dedup): {test_removed}')
print(f'Cancelled orders excluded: {len(cancelled)}')
print(f'Refund rows kept separately: {len(refunds)}')
print(
    f'Q1  - Cleaned DELIVERED orders (all 16 weeks): {len(delivered)}'
)