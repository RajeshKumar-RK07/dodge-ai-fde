import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

random.seed(42)
np.random.seed(42)

def random_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))

start_date = datetime(2023, 1, 1)
end_date = datetime(2024, 6, 30)

# Customers
customers = pd.DataFrame({
    'customer_id': [f'C{str(i).zfill(3)}' for i in range(1, 31)],
    'customer_name': [f'Customer {i}' for i in range(1, 31)],
    'region': random.choices(['North', 'South', 'East', 'West', 'Central'], k=30),
    'city': random.choices(['Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Hyderabad', 'Pune', 'Kolkata'], k=30),
    'country': ['India'] * 30,
    'credit_limit': np.random.choice([50000, 100000, 200000, 500000], size=30).tolist()
})

# Products / Materials
products = pd.DataFrame({
    'product_id': [f'MAT{str(i).zfill(3)}' for i in range(1, 21)],
    'product_name': [f'Material {i}' for i in range(1, 21)],
    'category': random.choices(['Electronics', 'Mechanical', 'Chemical', 'Textile', 'Software'], k=20),
    'unit': random.choices(['EA', 'KG', 'MT', 'LT', 'BOX'], k=20),
    'base_price': np.random.randint(100, 10000, size=20).tolist()
})

# Plants
plants = pd.DataFrame({
    'plant_id': ['P001', 'P002', 'P003', 'P004', 'P005'],
    'plant_name': ['Mumbai Plant', 'Delhi Plant', 'Bangalore Plant', 'Chennai Plant', 'Hyderabad Plant'],
    'city': ['Mumbai', 'Delhi', 'Bangalore', 'Chennai', 'Hyderabad']
})

# Sales Orders
sales_orders_list = []
order_items_list = []
item_counter = 1

for i in range(1, 101):
    order_id = f'SO{str(i).zfill(4)}'
    cust = random.choice(customers['customer_id'].tolist())
    order_date = random_date(start_date, end_date)
    status = random.choices(['Completed', 'In Progress', 'Cancelled'], weights=[0.7, 0.2, 0.1])[0]
    sales_orders_list.append({
        'order_id': order_id,
        'customer_id': cust,
        'order_date': order_date.strftime('%Y-%m-%d'),
        'status': status,
        'total_amount': 0
    })
    num_items = random.randint(1, 4)
    for j in range(num_items):
        prod = random.choice(products['product_id'].tolist())
        qty = random.randint(1, 50)
        price = int(products[products['product_id'] == prod]['base_price'].values[0])
        order_items_list.append({
            'item_id': f'ITEM{str(item_counter).zfill(5)}',
            'order_id': order_id,
            'product_id': prod,
            'quantity': qty,
            'unit_price': price,
            'total_price': qty * price
        })
        item_counter += 1

sales_orders_df = pd.DataFrame(sales_orders_list)
order_items_df = pd.DataFrame(order_items_list)
totals = order_items_df.groupby('order_id')['total_price'].sum()
sales_orders_df['total_amount'] = sales_orders_df['order_id'].map(totals)

# Deliveries
deliveries_list = []
for _, order in sales_orders_df.iterrows():
    if order['status'] in ['Completed', 'In Progress'] and random.random() > 0.1:
        delivery_date = datetime.strptime(order['order_date'], '%Y-%m-%d') + timedelta(days=random.randint(1, 14))
        deliveries_list.append({
            'delivery_id': f'DEL{str(len(deliveries_list)+1).zfill(4)}',
            'order_id': order['order_id'],
            'customer_id': order['customer_id'],
            'plant_id': random.choice(plants['plant_id'].tolist()),
            'delivery_date': delivery_date.strftime('%Y-%m-%d'),
            'delivery_status': random.choices(['Delivered', 'In Transit', 'Pending'], weights=[0.75, 0.15, 0.10])[0],
            'quantity_delivered': random.randint(1, 20)
        })

deliveries_df = pd.DataFrame(deliveries_list)

# Invoices
invoices_list = []
for _, dlv in deliveries_df[deliveries_df['delivery_status'] == 'Delivered'].iterrows():
    if random.random() > 0.08:
        invoice_date = datetime.strptime(dlv['delivery_date'], '%Y-%m-%d') + timedelta(days=random.randint(1, 7))
        order_amount = float(sales_orders_df[sales_orders_df['order_id'] == dlv['order_id']]['total_amount'].values[0])
        invoices_list.append({
            'invoice_id': f'INV{str(len(invoices_list)+1).zfill(4)}',
            'delivery_id': dlv['delivery_id'],
            'order_id': dlv['order_id'],
            'customer_id': dlv['customer_id'],
            'invoice_date': invoice_date.strftime('%Y-%m-%d'),
            'amount': round(order_amount * random.uniform(0.9, 1.0), 2),
            'invoice_status': random.choices(['Paid', 'Unpaid', 'Partially Paid'], weights=[0.6, 0.25, 0.15])[0],
            'due_date': (invoice_date + timedelta(days=30)).strftime('%Y-%m-%d')
        })

invoices_df = pd.DataFrame(invoices_list)

# Payments / Journal Entries
payments_list = []
for _, inv in invoices_df[invoices_df['invoice_status'].isin(['Paid', 'Partially Paid'])].iterrows():
    pay_date = datetime.strptime(inv['invoice_date'], '%Y-%m-%d') + timedelta(days=random.randint(1, 30))
    amount_paid = inv['amount'] if inv['invoice_status'] == 'Paid' else round(inv['amount'] * random.uniform(0.3, 0.7), 2)
    payments_list.append({
        'payment_id': f'PAY{str(len(payments_list)+1).zfill(4)}',
        'invoice_id': inv['invoice_id'],
        'order_id': inv['order_id'],
        'customer_id': inv['customer_id'],
        'payment_date': pay_date.strftime('%Y-%m-%d'),
        'amount_paid': round(float(amount_paid), 2),
        'payment_method': random.choice(['Bank Transfer', 'Cheque', 'Online', 'Cash']),
        'journal_entry_id': f'JE{str(len(payments_list)+1).zfill(4)}'
    })

payments_df = pd.DataFrame(payments_list)

os.makedirs('data', exist_ok=True)
customers.to_csv('data/customers.csv', index=False)
products.to_csv('data/products.csv', index=False)
plants.to_csv('data/plants.csv', index=False)
sales_orders_df.to_csv('data/sales_orders.csv', index=False)
order_items_df.to_csv('data/order_items.csv', index=False)
deliveries_df.to_csv('data/deliveries.csv', index=False)
invoices_df.to_csv('data/invoices.csv', index=False)
payments_df.to_csv('data/payments.csv', index=False)

print(f"Customers: {len(customers)}")
print(f"Products: {len(products)}")
print(f"Sales Orders: {len(sales_orders_df)}")
print(f"Order Items: {len(order_items_df)}")
print(f"Deliveries: {len(deliveries_df)}")
print(f"Invoices: {len(invoices_df)}")
print(f"Payments: {len(payments_df)}")
print("Sample data generated successfully!")
