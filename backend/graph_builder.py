import sqlite3
import pandas as pd
from database import DB_PATH, get_connection

def build_graph():
    """Build a graph from the ERP database."""
    conn = get_connection()
    
    nodes = []
    edges = []
    seen_nodes = set()

    def add_node(node_id, node_type, label, properties=None):
        if node_id not in seen_nodes:
            seen_nodes.add(node_id)
            nodes.append({
                "id": node_id,
                "type": node_type,
                "label": label,
                "properties": properties or {}
            })

    def add_edge(source, target, relation):
        edges.append({"source": source, "target": target, "relation": relation})

    # Load tables
    try:
        orders = pd.read_sql("SELECT * FROM sales_orders LIMIT 50", conn)
        items = pd.read_sql("SELECT * FROM order_items LIMIT 100", conn)
        customers = pd.read_sql("SELECT * FROM customers", conn)
        products = pd.read_sql("SELECT * FROM products", conn)
        deliveries = pd.read_sql("SELECT * FROM deliveries LIMIT 50", conn)
        invoices = pd.read_sql("SELECT * FROM invoices LIMIT 50", conn)
        payments = pd.read_sql("SELECT * FROM payments LIMIT 50", conn)
        plants = pd.read_sql("SELECT * FROM plants", conn)
    except Exception as e:
        print(f"Error loading graph data: {e}")
        return {"nodes": [], "edges": []}
    finally:
        conn.close()

    # Add customer nodes
    for _, row in customers.iterrows():
        add_node(
            f"customer_{row['customer_id']}",
            "Customer",
            row['customer_name'],
            {"id": row['customer_id'], "region": row['region'], "city": row['city']}
        )

    # Add product nodes
    for _, row in products.iterrows():
        add_node(
            f"product_{row['product_id']}",
            "Product",
            row['product_name'],
            {"id": row['product_id'], "category": row['category'], "price": row['base_price']}
        )

    # Add plant nodes
    for _, row in plants.iterrows():
        add_node(
            f"plant_{row['plant_id']}",
            "Plant",
            row['plant_name'],
            {"id": row['plant_id'], "city": row['city']}
        )

    # Add order nodes + customer edges
    for _, row in orders.iterrows():
        add_node(
            f"order_{row['order_id']}",
            "SalesOrder",
            row['order_id'],
            {"status": row['status'], "date": row['order_date'], "amount": row['total_amount']}
        )
        cust_node = f"customer_{row['customer_id']}"
        if cust_node in seen_nodes:
            add_edge(cust_node, f"order_{row['order_id']}", "PLACED")

    # Add order item nodes + edges
    for _, row in items.iterrows():
        order_node = f"order_{row['order_id']}"
        if order_node in seen_nodes:
            item_node = f"item_{row['item_id']}"
            add_node(
                item_node,
                "OrderItem",
                f"Item-{row['item_id']}",
                {"qty": row['quantity'], "price": row['unit_price'], "total": row['total_price']}
            )
            add_edge(order_node, item_node, "CONTAINS")
            prod_node = f"product_{row['product_id']}"
            if prod_node in seen_nodes:
                add_edge(item_node, prod_node, "IS_MATERIAL")

    # Add delivery nodes + edges
    for _, row in deliveries.iterrows():
        order_node = f"order_{row['order_id']}"
        if order_node in seen_nodes:
            del_node = f"delivery_{row['delivery_id']}"
            add_node(
                del_node,
                "Delivery",
                row['delivery_id'],
                {"status": row['delivery_status'], "date": row['delivery_date']}
            )
            add_edge(order_node, del_node, "HAS_DELIVERY")
            plant_node = f"plant_{row['plant_id']}"
            if plant_node in seen_nodes:
                add_edge(del_node, plant_node, "SHIPPED_FROM")

    # Add invoice nodes + edges
    for _, row in invoices.iterrows():
        order_node = f"order_{row['order_id']}"
        del_node = f"delivery_{row['delivery_id']}"
        if order_node in seen_nodes:
            inv_node = f"invoice_{row['invoice_id']}"
            add_node(
                inv_node,
                "Invoice",
                row['invoice_id'],
                {"status": row['invoice_status'], "amount": row['amount'], "date": row['invoice_date']}
            )
            add_edge(order_node, inv_node, "BILLED_AS")
            if del_node in seen_nodes:
                add_edge(del_node, inv_node, "TRIGGERS_INVOICE")

    # Add payment nodes + edges
    for _, row in payments.iterrows():
        inv_node = f"invoice_{row['invoice_id']}"
        if inv_node in seen_nodes:
            pay_node = f"payment_{row['payment_id']}"
            add_node(
                pay_node,
                "Payment",
                row['payment_id'],
                {"method": row['payment_method'], "amount": row['amount_paid'],
                 "date": row['payment_date'], "journal": row['journal_entry_id']}
            )
            add_edge(inv_node, pay_node, "SETTLED_BY")

    return {"nodes": nodes, "edges": edges}


def get_graph_stats():
    """Return summary statistics about the graph."""
    conn = get_connection()
    stats = {}
    tables = ["sales_orders", "customers", "products", "deliveries", "invoices", "payments", "order_items", "plants"]
    for table in tables:
        try:
            count = pd.read_sql(f"SELECT COUNT(*) as cnt FROM {table}", conn)
            stats[table] = int(count['cnt'].values[0])
        except:
            stats[table] = 0
    conn.close()
    return stats
