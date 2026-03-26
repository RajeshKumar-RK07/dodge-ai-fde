from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

from database import setup_database, get_connection, get_schema_description
from graph_builder import build_graph, get_graph_stats
from llm import query_llm

app = FastAPI(title="Dodge AI - ERP Context Graph API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize DB on startup
@app.on_event("startup")
def startup_event():
    import subprocess, sys, os
    # Auto-generate sample data if CSVs don't exist
    if not os.path.exists("data/sales_orders.csv"):
        print("Generating sample data...")
        subprocess.run([sys.executable, "generate_sample_data.py"], check=True)
    setup_database()
    print("Startup complete.")

# -------------------------------------------------------------------
# Models
# -------------------------------------------------------------------
class ChatRequest(BaseModel):
    question: str
    conversation_history: Optional[list] = []

# -------------------------------------------------------------------
# Routes
# -------------------------------------------------------------------
@app.get("/")
def root():
    return {"status": "ok", "message": "Dodge AI ERP Graph API is running"}

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/graph")
def get_graph():
    """Return full graph data for visualization."""
    try:
        graph = build_graph()
        return graph
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/graph/stats")
def graph_stats():
    """Return record counts per entity."""
    return get_graph_stats()

@app.get("/graph/node/{node_id}")
def get_node(node_id: str):
    """Get details for a specific node."""
    conn = get_connection()
    import pandas as pd
    
    # Parse node type and id
    parts = node_id.split("_", 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid node_id format")
    
    node_type, entity_id = parts[0], parts[1]
    
    table_map = {
        "order": ("sales_orders", "order_id"),
        "customer": ("customers", "customer_id"),
        "product": ("products", "product_id"),
        "delivery": ("deliveries", "delivery_id"),
        "invoice": ("invoices", "invoice_id"),
        "payment": ("payments", "payment_id"),
        "plant": ("plants", "plant_id"),
        "item": ("order_items", "item_id"),
    }
    
    if node_type not in table_map:
        raise HTTPException(status_code=404, detail="Unknown node type")
    
    table, id_col = table_map[node_type]
    try:
        df = pd.read_sql(f"SELECT * FROM {table} WHERE {id_col} = ?", conn, params=[entity_id])
        conn.close()
        if df.empty:
            raise HTTPException(status_code=404, detail="Node not found")
        return df.to_dict("records")[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chat")
def chat(req: ChatRequest):
    """Process a natural language question about the ERP data."""
    if not req.question or not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    result = query_llm(req.question)
    return result

@app.get("/schema")
def get_schema():
    """Return the database schema description."""
    return {"schema": get_schema_description()}

@app.get("/sample-queries")
def sample_queries():
    """Return example queries users can try."""
    return {
        "queries": [
            "Which products are associated with the highest number of billing documents?",
            "Trace the full flow of invoice INV0001 (Sales Order → Delivery → Billing → Journal Entry)",
            "Identify sales orders that have been delivered but not billed",
            "Show me the top 5 customers by total order amount",
            "Which orders have been billed without a corresponding delivery?",
            "What is the total unpaid invoice amount by region?",
            "How many orders are in each status?",
            "Which plant handles the most deliveries?",
            "Show me all payments made via Bank Transfer in 2024",
            "List all orders with incomplete flows (missing delivery or invoice)"
        ]
    }
