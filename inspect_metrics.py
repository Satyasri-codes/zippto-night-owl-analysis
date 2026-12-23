import pandas as pd

delivered = pd.read_csv(
    'cleaned_delivered_orders.csv', parse_dates=['created_at_ist']
)
refunds = pd.read_csv('cleaned_refunds.csv', parse_dates=['created_at_ist'])
exp = pd.read_csv('experiment_assignment.csv')
stores = pd.read_csv('stores.csv')

print('--- 1. DATE RANGE CHECK ---')
print('Delivered min:', delivered['created_at_ist'].min())
print('Delivered max:', delivered['created_at_ist'].max())

launch = pd.Timestamp('2026-09-28 00:00:00')
post = delivered[delivered['created_at_ist'] >= launch]
print('Post-launch delivered orders:', len(post))
print('Post-launch min:', post['created_at_ist'].min())
print('Post-launch max:', post['created_at_ist'].max())

# Check if any night orders (00:00 - 04:00) exist BEFORE launch or in non-night stores
pre_night = delivered[
    (delivered['created_at_ist'] < launch)
    & (delivered['created_at_ist'].dt.hour < 4)
]
print('Pre-launch night orders:', len(pre_night))

post_night = post[post['created_at_ist'].dt.hour < 4]
non_night_stores = set(stores[stores['night_enabled'] == False]['store_id'])
print(
    'Post-launch night orders in night_enabled=False stores:',
    post_night['store_id'].isin(non_night_stores).sum(),
)

print('\n--- 2. EXPERIMENT ASSIGNMENT CHECK ---')
print('Total rows in exp:', len(exp))
print('Unique customers in exp:', exp['customer_id'].nunique())
print(
    'Experiment groups:',
    exp['experiment_group'].value_counts(dropna=False).to_dict(),
)
print('assigned_at min/max:', exp['assigned_at'].min(), 'to', exp['assigned_at'].max())

print('\n--- 3. REFUNDS LINK CHECK ---')
# Check if refunds match delivered orders or cancelled orders
matched_deliv = refunds['orig_order_id'].isin(set(delivered['order_id'])).sum()
print(f'Refunds matching a DELIVERED order_id: {matched_deliv} / {len(refunds)}')