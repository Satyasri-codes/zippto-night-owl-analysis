import pandas as pd

orders = pd.read_csv('orders.csv')

print('--- 1. DUPLICATES & REFUNDS CHECK ---')
print('Exact full-row duplicates:', orders.duplicated().sum())
print(
    'Duplicate (order_id, status) pairs:',
    orders.duplicated(subset=['order_id', 'status']).sum(),
)

# Check how REFUNDED rows look
refunds = orders[orders['status'] == 'REFUNDED']
print('\nSample REFUNDED rows:\n', refunds[['order_id', 'status', 'gmv', 'discount', 'delivery_fee']].head(3))

# Check if refunded order_ids also have a DELIVERED row
deliv_ids = set(orders[orders['status'] == 'DELIVERED']['order_id'])
ref_ids = set(refunds['order_id'])
print('Refunded order_ids that also have DELIVERED row:', len(ref_ids.intersection(deliv_ids)))

print('\n--- 2. TIMESTAMPS BY SOURCE_SYSTEM ---')
for sys, grp in orders.groupby('source_system'):
    print(f'\nSource: {sys} (total rows: {len(grp)})')
    print(grp['created_at'].head(5).tolist())

print('\n--- 3. STORES & RIDER COST ---')
print(pd.read_csv('stores.csv'))
print(pd.read_csv('cost_rider_by_hour.csv'))