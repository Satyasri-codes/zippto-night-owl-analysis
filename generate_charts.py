import os
import json
import pandas as pd
import matplotlib.pyplot as plt

# Create charts directory
os.makedirs('charts', exist_ok=True)

# Load cleaned data
delivered = pd.read_csv(
    'cleaned_delivered_orders.csv', parse_dates=['created_at_ist']
)
refunds = pd.read_csv('cleaned_refunds.csv', parse_dates=['created_at_ist'])
stores = pd.read_csv('stores.csv')
rider_cost = pd.read_csv('cost_rider_by_hour.csv')
exp = pd.read_csv('experiment_assignment.csv')

with open('cost_sheet.json') as f:
  costs = json.load(f)

launch_dt = pd.Timestamp('2026-09-28 00:00:00')
total_nights = 56

delivered['hour'] = delivered['created_at_ist'].dt.hour
delivered['is_night'] = delivered['hour'].between(0, 3)
delivered['since_launch'] = delivered['created_at_ist'] >= launch_dt
delivered['is_on_time'] = (
    delivered['delivered_minutes'] <= delivered['promised_minutes']
)
delivered = delivered.merge(rider_cost, on='hour', how='left')

gm_rate = costs['gross_margin_on_goods']
pkg_cost = costs['packaging_cost_per_order']
store_night_cost = costs['night_store_cost_per_store_per_night_inr']

delivered['net_revenue'] = (
    gm_rate * (delivered['gmv'] - delivered['discount'])
    + delivered['delivery_fee']
)
delivered['var_margin'] = (
    delivered['net_revenue'] - delivered['rider_cost_per_order'] - pkg_cost
)

post = delivered[delivered['since_launch']].copy()
night_post = post[post['is_night']].copy()
day_post = post[~post['is_night']].copy()

# --- DEEP DIVE 1: Experiment Profitability Check (free_delivery vs control) ---
night_exp = night_post.merge(exp, on='customer_id', how='inner')
exp_summary = night_exp.groupby('experiment_group').agg(
    orders=('order_id', 'count'),
    avg_gmv=('gmv', 'mean'),
    avg_deliv_fee=('delivery_fee', 'mean'),
    avg_var_margin=('var_margin', 'mean'),
    total_var_margin=('var_margin', 'sum'),
)
group_sizes = exp['experiment_group'].value_counts()
exp_summary['assigned_users'] = group_sizes
exp_summary['orders_per_user'] = (
    exp_summary['orders'] / exp_summary['assigned_users']
)
exp_summary['var_margin_per_user'] = (
    exp_summary['total_var_margin'] / exp_summary['assigned_users']
)

print('=== DEEP DIVE 1: EXPERIMENT PROFITABILITY (NIGHT ORDERS) ===')
print(exp_summary[['assigned_users', 'orders', 'orders_per_user', 'avg_gmv', 'avg_deliv_fee', 'avg_var_margin', 'var_margin_per_user']])

# --- DEEP DIVE 2: City Store Utilization (Orders per Store-Night) ---
print('\n=== DEEP DIVE 2: CITY STORE-NIGHT UTILIZATION ===')
for city, grp in night_post.groupby('city_clean'):
  c_stores = int(
      stores[(stores['city'] == city) & (stores['night_enabled'])][
          'store_id'
      ].nunique()
  )
  store_nights = c_stores * total_nights
  orders_per_sn = len(grp) / store_nights
  var_m = grp['var_margin'].mean()
  breakeven_orders_per_sn = store_night_cost / var_m
  print(
      f'{city:10s} | Orders/Store-Night: {orders_per_sn:5.2f} | Breakeven needed: {breakeven_orders_per_sn:5.2f} | Avg Var Margin: INR {var_m:.2f}'
  )

# =====================================================================
# GENERATE 4 CLEAN CHARTS FOR README & WALKTHROUGH
# =====================================================================
plt.style.use('seaborn-v0_8-whitegrid')

# Chart 1: Net GMV by City Since Launch (Q2)
ref_joined = refunds[['orig_order_id', 'gmv']].rename(
    columns={'gmv': 'refund_gmv'}
)
ref_joined = ref_joined.merge(
    post[['order_id', 'city_clean']],
    left_on='orig_order_id',
    right_on='order_id',
    how='inner',
)
city_net_gmv = (
    post.groupby('city_clean')['gmv']
    .sum()
    .add(ref_joined.groupby('city_clean')['refund_gmv'].sum(), fill_value=0)
    .sort_values(ascending=True)
) / 1e7  # in Crores

fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(
    city_net_gmv.index,
    city_net_gmv.values,
    color=['#64748b', '#475569', '#2563eb', '#1d4ed8'],
)
ax.set_title(
    'Net GMV by City Since Launch (INR Crores)', fontsize=13, fontweight='bold'
)
ax.set_xlabel('Net GMV (INR Crores)')
for bar in bars:
  w = bar.get_width()
  ax.text(
      w + 0.05,
      bar.get_y() + bar.get_height() / 2,
      f'₹{w:.2f} Cr',
      va='center',
      fontweight='bold',
  )
ax.set_xlim(0, max(city_net_gmv.values) * 1.18)
plt.tight_layout()
plt.savefig('charts/1_net_gmv_by_city.png', dpi=150)
plt.close()

# Chart 2: Night vs Day Performance Comparison (Q4, Q5, Q6, Q9)
fig, axes = plt.subplots(1, 3, figsize=(12, 4))

# Subplot A: AOV
axes[0].bar(
    ['Night (00-04)', 'Day (04-24)'],
    [night_post['gmv'].mean(), day_post['gmv'].mean()],
    color=['#1e293b', '#3b82f6'],
)
axes[0].set_title('Avg Order Value (INR)', fontweight='bold')
for i, v in enumerate([night_post['gmv'].mean(), day_post['gmv'].mean()]):
  axes[0].text(i, v + 12, f'₹{v:.0f}', ha='center', fontweight='bold')
axes[0].set_ylim(0, 680)

# Subplot B: On-Time %
axes[1].bar(
    ['Night (00-04)', 'Day (04-24)'],
    [night_post['is_on_time'].mean() * 100, day_post['is_on_time'].mean() * 100],
    color=['#10b981', '#60a5fa'],
)
axes[1].set_title('On-Time Delivery (%)', fontweight='bold')
for i, v in enumerate(
    [night_post['is_on_time'].mean() * 100, day_post['is_on_time'].mean() * 100]
):
  axes[1].text(i, v + 2, f'{v:.1f}%', ha='center', fontweight='bold')
axes[1].set_ylim(0, 95)

# Subplot C: Contribution Margin / Order
night_cm = (night_post['var_margin'].sum() - (16 * 56 * store_night_cost)) / len(
    night_post
)
day_cm = day_post['var_margin'].mean()
axes[2].bar(
    ['Night (00-04)', 'Day (04-24)'],
    [night_cm, day_cm],
    color=['#ef4444', '#10b981'],
)
axes[2].axhline(0, color='black', linewidth=0.8)
axes[2].set_title('Contribution Margin / Order (INR)', fontweight='bold')
axes[2].text(0, night_cm - 14, f'₹{night_cm:.2f}', ha='center', fontweight='bold', color='#b91c1c')
axes[2].text(1, day_cm + 4, f'₹{day_cm:.2f}', ha='center', fontweight='bold', color='#047857')
axes[2].set_ylim(-45, 120)

plt.suptitle('Night Owl vs Day Operations (Post-Launch)', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('charts/2_night_vs_day_metrics.png', dpi=150)
plt.close()

# Chart 3: Contribution Margin per Night Order by City (Q7)
city_cm_dict = {}
for city, grp in night_post.groupby('city_clean'):
  c_stores = int(
      stores[(stores['city'] == city) & (stores['night_enabled'])][
          'store_id'
      ].nunique()
  )
  c_cost = c_stores * total_nights * store_night_cost
  city_cm_dict[city] = (grp['var_margin'].sum() - c_cost) / len(grp)

city_cm_s = pd.Series(city_cm_dict).sort_values()
fig, ax = plt.subplots(figsize=(8, 4.5))
colors = ['#dc2626' if v < -20 else '#f59e0b' for v in city_cm_s.values]
bars = ax.barh(city_cm_s.index, city_cm_s.values, color=colors)
ax.axvline(0, color='black', linewidth=1)
ax.set_title(
    'Contribution Margin per Night Order by City (INR)',
    fontsize=13,
    fontweight='bold',
)
ax.set_xlabel('Contribution Margin per Order (INR)')
for bar in bars:
  w = bar.get_width()
  ax.text(
      w - 1.5,
      bar.get_y() + bar.get_height() / 2,
      f'₹{w:.2f}',
      va='center',
      ha='right',
      color='white',
      fontweight='bold',
  )
ax.set_xlim(-62, 5)
plt.tight_layout()
plt.savefig('charts/3_night_cm_by_city.png', dpi=150)
plt.close()

# Chart 4: Free Delivery Experiment Impact (Q12)
fig, ax = plt.subplots(figsize=(6.5, 4.2))
groups = ['Control Group\n(n=20,902)', 'Free Delivery Group\n(n=21,098)']
vals = [
    exp_summary.loc['control', 'orders_per_user'],
    exp_summary.loc['free_delivery', 'orders_per_user'],
]
bars = ax.bar(groups, vals, color=['#64748b', '#16a34a'], width=0.5)
ax.set_title(
    'Night Orders per Assigned User (+14.85% Lift)',
    fontsize=13,
    fontweight='bold',
)
ax.set_ylabel('Night Orders per User')
for bar in bars:
  h = bar.get_height()
  ax.text(
      bar.get_x() + bar.get_width() / 2,
      h + 0.02,
      f'{h:.4f}',
      ha='center',
      fontweight='bold',
  )
ax.set_ylim(0, 0.9)
plt.tight_layout()
plt.savefig('charts/4_experiment_lift.png', dpi=150)
plt.close()

print('\nAll 4 charts saved successfully inside charts/ folder!')