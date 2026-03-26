import sqlite3
import pandas as pd
import os

DB_PATH = "data/erp.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def setup_database():
    """Load all CSVs into SQLite database."""
    os.makedirs("data", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)

    table_files = {
        "customers": "data/customers.csv",
        "products": "data/products.csv",
        "plants": "data/plants.csv",
        "sales_orders": "data/sales_orders.csv",
        "order_items": "data/order_items.csv",
        "deliveries": "data/deliveries.csv",
        "invoices": "data/invoices.csv",
        "payments": "data/payments.csv",
    }

    for table, filepath in table_files.items():
        if os.path.exists(filepath):
            df = pd.read_csv(filepath)
            df.columns = df.columns.str.lower().str.strip().str.replace(" ", "_")
            df.to_sql(table, conn, if_exists="replace", index=False)
            print(f"Loaded {table}: {len(df)} rows")
        else:
            print(f"Warning: {filepath} not found, skipping {table}")

    conn.close()
    print("Database ready.")

def get_schema_description():
    return """
Available tables and their columns:

1. sales_orders(order_id, customer_id, order_date, status, total_amount)
   - status values: 'Completed', 'In Progress', 'Cancelled'

2. order_items(item_id, order_id, product_id, quantity, unit_price, total_price)

3. customers(customer_id, customer_name, region, city, country, credit_limit)

4. products(product_id, product_name, category, unit, base_price)

5. plants(plant_id, plant_name, city)

6. deliveries(delivery_id, order_id, customer_id, plant_id, delivery_date, delivery_status, quantity_delivered)
   - delivery_status values: 'Delivered', 'In Transit', 'Pending'

7. invoices(invoice_id, delivery_id, order_id, customer_id, invoice_date, amount, invoice_status, due_date)
   - invoice_status values: 'Paid', 'Unpaid', 'Partially Paid'

8. payments(payment_id, invoice_id, order_id, customer_id, payment_date, amount_paid, payment_method, journal_entry_id)
   - payment_method values: 'Bank Transfer', 'Cheque', 'Online', 'Cash'

Key relationships:
- sales_orders.customer_id -> customers.customer_id
- order_items.order_id -> sales_orders.order_id
- order_items.product_id -> products.product_id
- deliveries.order_id -> sales_orders.order_id
- deliveries.plant_id -> plants.plant_id
- invoices.delivery_id -> deliveries.delivery_id
- invoices.order_id -> sales_orders.order_id
- payments.invoice_id -> invoices.invoice_id
"""
