# Dodge AI — ERP Context Graph System

A graph-based data modeling and natural language query system for ERP data.

## Live Demo
> Coming soon after deployment

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (HTML + D3.js)               │
│   ┌─────────────────────┐  ┌──────────────────────────┐ │
│   │  Graph Visualization│  │  Chat Query Interface    │ │
│   │  (D3 Force Graph)   │  │  (NL → SQL → Answer)     │ │
│   └─────────────────────┘  └──────────────────────────┘ │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP REST
┌────────────────────▼────────────────────────────────────┐
│                   Backend (FastAPI / Python)             │
│   ┌─────────────┐ ┌────────────┐ ┌───────────────────┐  │
│   │ Graph API   │ │  Chat API  │ │  Schema/Stats API │  │
│   └──────┬──────┘ └─────┬──────┘ └───────────────────┘  │
│          │              │                                 │
│   ┌──────▼──────┐ ┌─────▼────────────────────────────┐  │
│   │ NetworkX    │ │  LLM Service (Google Gemini)      │  │
│   │ Graph Build │ │  1. NL → SQL (structured prompt)  │  │
│   └─────────────┘ │  2. Execute SQL on SQLite         │  │
│                   │  3. Results → NL Summary           │  │
│   ┌───────────────▼──────────────────────────────────┐   │
│   │              SQLite Database (erp.db)            │   │
│   │  sales_orders | order_items | customers          │   │
│   │  products | plants | deliveries | invoices       │   │
│   │  payments                                        │   │
│   └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

## Graph Model

### Nodes (Entity Types)
| Type | Description | Color |
|---|---|---|
| Customer | Business customer | Green |
| SalesOrder | Purchase/sales order | Indigo |
| OrderItem | Line item in an order | Purple |
| Product | Material/product | Amber |
| Delivery | Shipment record | Blue |
| Invoice | Billing document | Orange |
| Payment | Journal entry / payment | Red |
| Plant | Warehouse/fulfillment center | Teal |

### Edges (Relationships)
| Relationship | From → To |
|---|---|
| PLACED | Customer → SalesOrder |
| CONTAINS | SalesOrder → OrderItem |
| IS_MATERIAL | OrderItem → Product |
| HAS_DELIVERY | SalesOrder → Delivery |
| SHIPPED_FROM | Delivery → Plant |
| BILLED_AS | SalesOrder → Invoice |
| TRIGGERS_INVOICE | Delivery → Invoice |
| SETTLED_BY | Invoice → Payment |

## Database Choice: SQLite

**Why SQLite over Neo4j/Postgres?**
- Zero-setup: runs without a server, ships as a single file
- SQLite handles all analytical queries needed for this use case
- NetworkX handles graph traversal in memory for visualization
- Easy to swap to Postgres for production without changing queries

**Tradeoff:** Neo4j would be better for deeply recursive graph traversals (e.g., multi-hop relationship queries). For this assignment's query patterns (JOINs across 3-4 tables), SQLite is sufficient and simpler.

## LLM Prompting Strategy

### Two-Stage Prompting

**Stage 1 — NL to SQL:**
```
System: You are an ERP analyst. You ONLY answer questions about these tables:
[full schema with column names and value enumerations]

Rules:
- Generate valid SQLite SQL inside <sql></sql> tags
- Never use DROP/DELETE/INSERT/UPDATE
- Always LIMIT to 50 rows
- For broken flows, use LEFT JOINs with IS NULL checks
- If off-topic, respond: GUARDRAIL: ...

User: [natural language question]
```

**Stage 2 — Results to NL:**
```
User asked: [question]
SQL: [executed query]
Results: [first 10 rows as JSON]

Provide a 2-4 sentence answer with specific numbers.
```

### Why two-stage?
- Keeps SQL generation clean (no need to format results)
- Allows showing raw SQL to users for transparency
- Easier to debug when SQL is wrong vs when summary is wrong

## Guardrails

### Layer 1 — Pre-filter (regex)
Fast keyword matching blocks obvious off-topic queries:
- General knowledge (weather, recipes, jokes, history)
- Unrelated technical questions (coding tutorials, math)
- Creative writing requests

### Layer 2 — LLM instruction
System prompt explicitly instructs the model to:
- Only use defined table schemas
- Return a `GUARDRAIL:` prefix for off-topic questions
- Only generate SELECT statements

### Layer 3 — SQL safety check
Before executing, checks for forbidden keywords:
`DROP, DELETE, INSERT, UPDATE, ALTER, CREATE, TRUNCATE`

## Setup Instructions

### Prerequisites
- Python 3.9+
- A free Google Gemini API key from https://ai.google.dev

### Quick Start

```bash
# 1. Clone and enter project
git clone <your-repo-url>
cd dodge-ai-fde

# 2. Setup backend
cd backend
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Add your Gemini API key
cp .env.example .env
# Edit .env and add: GEMINI_API_KEY=your_key_here

# 4. (Optional) If you have the original dataset, copy CSVs to backend/data/
# Otherwise, sample data is auto-generated on startup

# 5. Start the backend
uvicorn main:app --reload --port 8000

# 6. Open the frontend
# Open frontend/index.html in any browser
```

### Using Your Own Dataset
Place your CSV files in `backend/data/` with these filenames:
- `sales_orders.csv`
- `order_items.csv`
- `customers.csv`
- `products.csv`
- `plants.csv`
- `deliveries.csv`
- `invoices.csv`
- `payments.csv`

Then run: `python generate_sample_data.py` to reload.

## Example Queries Supported

1. **"Which products are associated with the highest number of billing documents?"**
   → JOINs order_items → invoices, groups by product, counts

2. **"Trace the full flow of invoice INV0001"**
   → JOINs invoices → deliveries → sales_orders → payments

3. **"Identify sales orders delivered but not billed"**
   → LEFT JOIN sales_orders → invoices WHERE invoice_id IS NULL

4. **"Top 5 customers by total order amount"**
   → JOINs customers → sales_orders, SUM, ORDER BY DESC LIMIT 5

5. **"Show unpaid invoices past due date"**
   → WHERE invoice_status = 'Unpaid' AND due_date < date('now')

## Project Structure

```
dodge-ai-fde/
├── backend/
│   ├── main.py                 # FastAPI app, routes
│   ├── database.py             # SQLite setup, schema description
│   ├── graph_builder.py        # NetworkX graph construction
│   ├── llm.py                  # Gemini integration, guardrails
│   ├── generate_sample_data.py # Sample data generator
│   ├── requirements.txt
│   ├── .env.example
│   └── data/                   # CSVs and erp.db (auto-created)
├── frontend/
│   └── index.html              # Single-file React + D3 app
├── sessions/                   # AI coding session logs
└── README.md
```

## API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/` | Health check |
| GET | `/graph` | Full graph (nodes + edges) |
| GET | `/graph/stats` | Record counts per entity |
| GET | `/graph/node/{id}` | Single node details |
| POST | `/chat` | NL query → SQL → NL answer |
| GET | `/schema` | DB schema description |
| GET | `/sample-queries` | Example queries |
