import json
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Zippto Night Owl Dashboard', layout='wide')
st.title('🦉 Zippto Night Owl — Unit Economics & Operations Dashboard')
st.caption(
    'Post-Launch Performance Analysis (Sep 28 – Nov 22, 2026 | 00:00–04:00 IST)'
)


@st.cache_data
def load_data():
  delivered = pd.read_csv(
      'cleaned_delivered_orders.csv', parse_dates=['created_at_ist']
  )
  refunds = pd.read_csv('cleaned_refunds.csv', parse_dates=['created_at_ist'])
  stores = pd.read_csv('stores.csv')
  rider_cost = pd.read_csv('cost_rider_by_hour.csv')
  with open('cost_sheet.json') as f:
    costs = json.load(f)

  launch_dt = pd.Timestamp('2026-09-28 00:00:00')
  delivered['hour'] = delivered['created_at_ist'].dt.hour
  delivered['window'] = delivered['hour'].apply(
      lambda h: 'Night (00:00-04:00)' if 0 <= h <= 3 else 'Day (04:00-24:00)'
  )
  delivered['since_launch'] = delivered['created_at_ist'] >= launch_dt
  delivered['is_on_time'] = (
      delivered['delivered_minutes'] <= delivered['promised_minutes']
  )
  delivered = delivered.merge(rider_cost, on='hour', how='left')

  gm_rate = costs['gross_margin_on_goods']
  pkg_cost = costs['packaging_cost_per_order']
  delivered['net_revenue'] = (
      gm_rate * (delivered['gmv'] - delivered['discount'])
      + delivered['delivery_fee']
  )
  delivered['var_margin'] = (
      delivered['net_revenue'] - delivered['rider_cost_per_order'] - pkg_cost
  )
  return delivered, refunds, stores, costs


delivered, refunds, stores, costs = load_data()
post = delivered[delivered['since_launch']].copy()

# Sidebar Filters
st.sidebar.header('Filters')
cities = ['All Cities'] + sorted(post['city_clean'].unique().tolist())
selected_city = st.sidebar.selectbox('Select City', cities)
windows = ['All Orders', 'Night (00:00-04:00)', 'Day (04:00-24:00)']
selected_window = st.sidebar.selectbox('Select Time Window', windows)

filtered = post.copy()
if selected_city != 'All Cities':
  filtered = filtered[filtered['city_clean'] == selected_city]
if selected_window != 'All Orders':
  filtered = filtered[filtered['window'] == selected_window]

# Fixed store-night cost calculation for night orders
night_sub = filtered[filtered['window'] == 'Night (00:00-04:00)']
if selected_city == 'All Cities':
  n_stores = int(stores[stores['night_enabled']]['store_id'].nunique())
else:
  n_stores = int(
      stores[
          (stores['city'] == selected_city) & (stores['night_enabled'])
      ]['store_id'].nunique()
  )
fixed_store_cost = (
    n_stores * 56 * costs['night_store_cost_per_store_per_night_inr']
    if len(night_sub) > 0
    else 0
)

total_orders = len(filtered)
gross_gmv = filtered['gmv'].sum()
aov = filtered['gmv'].mean() if total_orders > 0 else 0
on_time_pct = filtered['is_on_time'].mean() * 100 if total_orders > 0 else 0
cm_per_order = (
    (filtered['var_margin'].sum() - fixed_store_cost) / total_orders
    if total_orders > 0
    else 0
)

# KPI Cards
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric('Delivered Orders', f'{total_orders:,}')
c2.metric('Gross GMV', f'₹{gross_gmv/1e7:.2f} Cr')
c3.metric('Avg Order Value', f'₹{aov:.2f}')
c4.metric('On-Time Delivery', f'{on_time_pct:.2f}%')
c5.metric('Contribution Margin / Order', f'₹{cm_per_order:.2f}')

st.divider()
col1, col2 = st.columns(2)
with col1:
  st.subheader('Orders by City')
  st.bar_chart(filtered.groupby('city_clean')['order_id'].count())
with col2:
  st.subheader('Average Order Value by City (INR)')
  st.bar_chart(filtered.groupby('city_clean')['gmv'].mean())