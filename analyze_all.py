import json
import pandas as pd

# 1. Load cleaned datasets & cost tables
raw = pd.read_csv('orders.csv')
delivered = pd.read_csv(
    'cleaned_delivered_orders.csv', parse_dates=['created_at_ist']
)
refunds = pd.read_csv('cleaned_refunds.csv', parse_dates=['created_at_ist'])
stores = pd.read_csv('stores.csv')
rider_cost = pd.read_csv('cost_rider_by_hour.csv')
exp = pd.read_csv('experiment_assignment.csv')

with open('cost_sheet.json') as f:
  costs = json.load(f)

# Key definitions
launch_dt = pd.Timestamp('2026-09-28 00:00:00')
end_dt = pd.Timestamp('2026-11-22 23:59:59')
total_nights = (end_dt.normalize() - launch_dt.normalize()).days + 1  # 56 nights

# Add helper columns to delivered orders
delivered['hour'] = delivered['created_at_ist'].dt.hour
delivered['is_night'] = delivered['hour'].between(0, 3)  # 00:00 to 04:00 IST
delivered['since_launch'] = delivered['created_at_ist'] >= launch_dt
delivered['is_on_time'] = (
    delivered['delivered_minutes'] <= delivered['promised_minutes']
)

# Merge rider cost by hour
delivered = delivered.merge(rider_cost, on='hour', how='left')

# Calculate per-order Net Revenue and Variable Contribution (before fixed night store cost)
# Net revenue = 22% of (GMV - discount) + delivery_fee
gm_rate = costs['gross_margin_on_goods']  # 0.22
pkg_cost = costs['packaging_cost_per_order']  # 7.0
store_night_cost = costs['night_store_cost_per_store_per_night_inr']  # 2300.0

delivered['net_revenue'] = (
    gm_rate * (delivered['gmv'] - delivered['discount'])
    + delivered['delivery_fee']
)
delivered['var_margin'] = (
    delivered['net_revenue'] - delivered['rider_cost_per_order'] - pkg_cost
)

# Link refunds to the original order's attributes (city, created_at_ist, is_night, since_launch)
ref_joined = refunds[['orig_order_id', 'gmv']].rename(
    columns={'gmv': 'refund_gmv'}
)
ref_joined = ref_joined.merge(
    delivered[[
        'order_id',
        'city_clean',
        'created_at_ist',
        'is_night',
        'since_launch',
    ]],
    left_on='orig_order_id',
    right_on='order_id',
    how='inner',
)

# Filter post-launch datasets
post = delivered[delivered['since_launch']].copy()
post_ref = ref_joined[ref_joined['since_launch']].copy()

print('====================================================')
print('ZIPPTO NIGHT OWL — ALL 12 BUSINESS METRICS')
print('====================================================')

# Q1, Q10, Q11 (from cleaning)
q11 = int(raw['created_at'].astype(str).str.endswith('Z').sum())
raw_sorted = raw.sort_values(by=['order_id', 'source_system'])
q10 = int(len(raw_sorted) - len(raw_sorted.drop_duplicates(subset=['order_id'])))
q1 = int(len(delivered))
print(f'\nQ1  - Delivered orders (all 16 weeks): {q1:,}')

# Q2 - Net GMV (GMV minus refunds) by city since launch, ranked
city_gmv = post.groupby('city_clean')['gmv'].sum()
city_ref = post_ref.groupby('city_clean')['refund_gmv'].sum()  # already negative
city_net_gmv = (city_gmv.add(city_ref, fill_value=0)).sort_values(
    ascending=False
)
print('\nQ2  - Net GMV by city since launch (Ranked):')
for rank, (city, val) in enumerate(city_net_gmv.items(), 1):
  print(f'      #{rank} {city}: INR {val:,.2f} (Gross GMV: {city_gmv[city]:,.2f}, Refunds: {city_ref.get(city, 0):,.2f})')

# Q3 - Share of orders since launch that are night orders (%)
night_post = post[post['is_night']]
day_post = post[~post['is_night']]
q3 = (len(night_post) / len(post)) * 100
print(
    f'\nQ3  - Night share of orders since launch: {q3:.2f}% ({len(night_post):,} / {len(post):,})'
)

# Q4 - Average Order Value (GMV) of night and day orders since launch
q4_night = night_post['gmv'].mean()
q4_day = day_post['gmv'].mean()
print(
    f'\nQ4  - AOV (GMV) since launch -> Night: INR {q4_night:,.2f} | Day: INR {q4_day:,.2f}'
)

# Q5 - On-time % for night and day orders since launch
q5_night = night_post['is_on_time'].mean() * 100
q5_day = day_post['is_on_time'].mean() * 100
print(
    f'\nQ5  - On-time % since launch -> Night: {q5_night:.2f}% | Day: {q5_day:.2f}%'
)

# Q6 - Contribution margin per order for night and day orders since launch
# Night store cost applies to all night-enabled stores across all 56 nights (including store-nights with 0 orders)
night_stores_total = int(stores['night_enabled'].sum())  # 16 stores
total_night_store_cost = night_stores_total * total_nights * store_night_cost

q6_night = (
    night_post['var_margin'].sum() - total_night_store_cost
) / len(night_post)
q6_day = day_post['var_margin'].mean()
print(
    f'\nQ6  - Contribution Margin / order -> Night: INR {q6_night:,.2f} | Day: INR {q6_day:,.2f}'
)
print(
    f'      (Night variable margin/order before store cost: INR {night_post["var_margin"].mean():,.2f}; Fixed store cost/order: INR {total_night_store_cost / len(night_post):,.2f})'
)

# Q7 - City with the most negative contribution margin per night order
print('\nQ7  - Contribution Margin per Night Order by City:')
city_night_cm = {}
for city, grp in night_post.groupby('city_clean'):
  c_stores = int(
      stores[(stores['city'] == city) & (stores['night_enabled'])]['store_id'].nunique()
  )
  c_store_cost = c_stores * total_nights * store_night_cost
  cm_per_order = (grp['var_margin'].sum() - c_store_cost) / len(grp)
  city_night_cm[city] = cm_per_order

for city, cm in sorted(city_night_cm.items(), key=lambda x: x[1]):
  print(f'      {city}: INR {cm:,.2f}')

# Q8 - Night repeat rate (% of customers with >=1 night order since launch who placed >=2)
cust_night_counts = night_post.groupby('customer_id')['order_id'].count()
q8 = (cust_night_counts >= 2).mean() * 100
print(
    f'\nQ8  - Night repeat rate: {q8:.2f}% ({(cust_night_counts >= 2).sum():,} / {len(cust_night_counts):,} customers)'
)

# Q9 - Refund rate (refunded GMV as % of GMV) for night and day orders since launch
night_gross_gmv = night_post['gmv'].sum()
day_gross_gmv = day_post['gmv'].sum()
night_ref_abs = abs(post_ref[post_ref['is_night']]['refund_gmv'].sum())
day_ref_abs = abs(post_ref[~post_ref['is_night']]['refund_gmv'].sum())

q9_night = (night_ref_abs / night_gross_gmv) * 100
q9_day = (day_ref_abs / day_gross_gmv) * 100
print(
    f'\nQ9  - Refund rate (% of GMV) -> Night: {q9_night:.2f}% | Day: {q9_day:.2f}%'
)

print(f'\nQ10 - Duplicate order rows removed: {q10:,}')
print(f'Q11 - Raw rows stamped in UTC: {q11:,}')

# Q12 - Experiment: night orders per assigned user (free_delivery vs control) and % lift
night_orders_per_cust = (
    night_post.groupby('customer_id')['order_id']
    .count()
    .rename('night_orders')
)
exp_merged = exp.merge(night_orders_per_cust, on='customer_id', how='left')
exp_merged['night_orders'] = exp_merged['night_orders'].fillna(0)

grp_rates = exp_merged.groupby('experiment_group')['night_orders'].mean()
fd_rate = grp_rates['free_delivery']
ctrl_rate = grp_rates['control']
lift_pct = ((fd_rate - ctrl_rate) / ctrl_rate) * 100
print(
    f'\nQ12 - Experiment Night Orders / Assigned User -> free_delivery: {fd_rate:.4f} | control: {ctrl_rate:.4f} | Lift: +{lift_pct:.2f}%'
)