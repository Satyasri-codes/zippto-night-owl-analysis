import pandas as pd

orders = pd.read_csv('orders.csv')

# Check rows where order_id is duplicated, but full row is NOT identical
dup_ids = orders[orders.duplicated(subset=['order_id'], keep=False)]
non_exact = dup_ids[~dup_ids.duplicated(keep=False)].sort_values('order_id')

print('Total rows with same order_id but slightly different values:', len(non_exact))
print(non_exact.head(6).to_string())

# Also check if any timestamps in 'app' end with Z, or any in 'legacy_pos' do NOT end with Z
print('\napp ending with Z:', orders[orders['source_system'] == 'app']['created_at'].str.endswith('Z').sum())
print('legacy_pos ending with Z:', orders[orders['source_system'] == 'legacy_pos']['created_at'].str.endswith('Z').sum())