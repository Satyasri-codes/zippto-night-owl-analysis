import json
import pandas as pd

# 1. Load orders and check columns & shape
orders = pd.read_csv('orders.csv')
print('--- ORDERS SHAPE & COLUMNS ---')
print('Total raw rows:', len(orders))
print('Columns:', list(orders.columns))
print('\nFirst 3 rows:\n', orders.head(3))

# 2. Check messy values (cities, source_system, status, test orders)
print('\n--- UNIQUE VALUES CHECK ---')
for col in ['city', 'source_system', 'status', 'is_test']:
  if col in orders.columns:
    print(f'\n{col}:', orders[col].value_counts(dropna=False).to_dict())

# 3. Check cost_sheet.json and other CSV headers
with open('cost_sheet.json') as f:
  print('\n--- COST SHEET ---')
  print(json.load(f))

for fname in [
    'customers.csv',
    'stores.csv',
    'riders.csv',
    'experiment_assignment.csv',
    'cost_rider_by_hour.csv',
]:
  df = pd.read_csv(fname)
  print(f'\n{fname} columns:', list(df.columns))