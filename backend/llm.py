import os
import re
import sqlite3
import pandas as pd
import requests
import json
from database import get_connection, get_schema_description

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

# -------------------------------------------------------------------
# Guardrails: off-topic detection
# -------------------------------------------------------------------
OFF_TOPIC_PATTERNS = [
    r"\bweather\b", r"\brecipe\b", r"\bjoke\b", r"\bpoem\b",
    r"\bcapital of\b", r"\bwho invented\b", r"\bwrite a story\b",
    r"\btell me about history\b", r"\bwhat is (quantum|physics|chemistry|biology)\b",
    r"\bsports\b", r"\bmovie\b", r"\bsong\b", r"\blyrics\b",
    r"\bcalculate \d", r"\bmath problem\b", r"\bcode for me\b",
    r"\bpython tutorial\b", r"\bjavascript\b(?! related to erp)",
]

ALLOWED_DOMAIN_KEYWORDS = [
    "order", "delivery", "invoice", "payment", "customer", "product",
    "material", "plant", "billing", "sales", "journal", "erp",
    "shipped", "billed", "unpaid", "paid", "pending", "completed",
    "flow", "trace", "broken", "incomplete", "status", "amount",
    "region", "city", "category", "quantity", "due", "credit",
    "how many", "which", "list", "show", "find", "top", "total",
    "average", "count", "sum", "highest", "lowest", "most", "least"
]

SYSTEM_PROMPT = """You are an ERP data analyst assistant for a business intelligence system.
You ONLY answer questions about the following ERP dataset.

{schema}

STRICT RULES:
1. You ONLY answer questions about this ERP dataset. 
2. If the question is unrelated to ERP data (orders, deliveries, invoices, payments, customers, products, plants), respond EXACTLY with:
   GUARDRAIL: This system is designed to answer questions related to the ERP dataset only. Please ask about orders, deliveries, invoices, payments, customers, or products.
3. Generate a valid SQLite SQL query to answer the question. Put it inside <sql></sql> tags.
4. The SQL must only query the tables listed above.
5. After the SQL, write "EXPLANATION:" followed by a one-line description of what the query does.
6. Never use DROP, DELETE, INSERT, UPDATE, or any DDL/DML other than SELECT.
7. Always LIMIT results to 50 rows max unless the user asks for all.
8. For questions about "full flow" or "tracing", use JOINs across sales_orders, deliveries, invoices, payments.
9. For "broken flows" - orders without deliveries, delivered but not invoiced, etc. - use LEFT JOINs and IS NULL checks.

Example format:
<sql>
SELECT o.order_id, o.status, COUNT(i.invoice_id) as invoice_count
FROM sales_orders o
LEFT JOIN invoices i ON o.order_id = i.order_id
GROUP BY o.order_id, o.status
LIMIT 20
</sql>
EXPLANATION: Counts invoices per sales order to find billing patterns.
"""

def is_off_topic(question: str) -> bool:
    q_lower = question.lower()
    # Check for off-topic patterns
    for pattern in OFF_TOPIC_PATTERNS:
        if re.search(pattern, q_lower):
            return True
    # Check if question has any domain keywords
    has_domain = any(kw in q_lower for kw in ALLOWED_DOMAIN_KEYWORDS)
    # Very short unrelated queries
    if len(question.strip()) < 5:
        return True
    return False

def call_gemini(prompt: str) -> str:
    if not GEMINI_API_KEY:
        return "ERROR: GEMINI_API_KEY not set. Please add it to your .env file."
    
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1024}
    }
    
    try:
        resp = requests.post(
            f"{GEMINI_URL}?key={GEMINI_API_KEY}",
            headers=headers,
            json=payload,
            timeout=30
        )
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except requests.exceptions.Timeout:
        return "ERROR: Request timed out. Please try again."
    except Exception as e:
        return f"ERROR: {str(e)}"

def execute_sql(sql: str):
    """Execute SQL and return results as list of dicts."""
    try:
        conn = get_connection()
        df = pd.read_sql_query(sql, conn)
        conn.close()
        return df.head(50).to_dict("records"), None
    except Exception as e:
        return None, str(e)

def summarize_results(question: str, sql: str, results: list) -> str:
    """Ask LLM to summarize query results in natural language."""
    if not results:
        return "The query returned no results."
    
    summary_prompt = f"""You are an ERP analyst. The user asked: "{question}"

SQL executed: {sql}
Results ({len(results)} rows, showing up to 10):
{json.dumps(results[:10], indent=2)}

Provide a clear, concise natural language answer (2-4 sentences).
Be specific with numbers and names from the results.
Do not repeat the SQL. Just answer the question directly."""
    
    return call_gemini(summary_prompt)

def query_llm(user_question: str):
    """Main entry point: NL question → SQL → results → NL answer."""
    
    # Guardrail check
    if is_off_topic(user_question):
        return {
            "answer": "This system is designed to answer questions related to the ERP dataset only. Please ask about orders, deliveries, invoices, payments, customers, or products.",
            "sql": None,
            "data": None,
            "guardrail_triggered": True
        }
    
    # Build prompt with schema
    prompt = SYSTEM_PROMPT.format(schema=get_schema_description())
    prompt += f"\n\nUser question: {user_question}"
    
    # Call LLM
    llm_response = call_gemini(prompt)
    
    if llm_response.startswith("ERROR:"):
        return {"answer": llm_response, "sql": None, "data": None, "guardrail_triggered": False}
    
    # Check if guardrail triggered by LLM
    if "GUARDRAIL:" in llm_response:
        return {
            "answer": "This system is designed to answer questions related to the ERP dataset only. Please ask about orders, deliveries, invoices, payments, customers, or products.",
            "sql": None,
            "data": None,
            "guardrail_triggered": True
        }
    
    # Extract SQL
    sql = None
    if "<sql>" in llm_response and "</sql>" in llm_response:
        sql = llm_response.split("<sql>")[1].split("</sql>")[0].strip()
    
    if not sql:
        return {"answer": llm_response, "sql": None, "data": None, "guardrail_triggered": False}
    
    # Safety check on SQL
    forbidden = ["drop ", "delete ", "insert ", "update ", "alter ", "create ", "truncate "]
    if any(kw in sql.lower() for kw in forbidden):
        return {
            "answer": "Query blocked for safety reasons.",
            "sql": sql,
            "data": None,
            "guardrail_triggered": True
        }
    
    # Execute SQL
    results, error = execute_sql(sql)
    if error:
        return {
            "answer": f"SQL execution error: {error}. The query may reference incorrect column names.",
            "sql": sql,
            "data": None,
            "guardrail_triggered": False
        }
    
    # Summarize results
    answer = summarize_results(user_question, sql, results)
    
    return {
        "answer": answer,
        "sql": sql,
        "data": results,
        "guardrail_triggered": False
    }
