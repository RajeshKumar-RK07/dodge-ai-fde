# AI Coding Session Log — Dodge AI FDE Assignment
**Tool Used:** Claude (claude.ai)  
**Date:** March 2026  

---

## Session Overview

Used Claude to architect and build the full ERP Context Graph system end-to-end.

---

## Key Prompts & Workflows

### Prompt 1 — Architecture Decision
**User:** "I need to build a graph-based ERP data system with NL queries. What stack should I use?"

**Claude's Response Summary:**
- Recommended FastAPI + SQLite + NetworkX for simplicity and zero-setup
- Suggested two-stage LLM prompting: NL→SQL then SQL results→NL summary
- Advised against Neo4j for this use case (overkill for 3-4 table JOINs)
- Recommended Google Gemini free tier to avoid API costs

**Decision Made:** SQLite over Neo4j because analytical queries here are JOIN-based (not multi-hop traversals), and SQLite ships with zero infrastructure overhead.

---

### Prompt 2 — Graph Data Model
**User:** "How should I model the ERP entities as a graph? What are the nodes and edges?"

**Claude's Response Summary:**
Defined 8 node types: Customer, SalesOrder, OrderItem, Product, Delivery, Plant, Invoice, Payment

Defined edges:
- Customer → SalesOrder (PLACED)
- SalesOrder → OrderItem (CONTAINS)  
- OrderItem → Product (IS_MATERIAL)
- SalesOrder → Delivery (HAS_DELIVERY)
- Delivery → Plant (SHIPPED_FROM)
- SalesOrder → Invoice (BILLED_AS)
- Delivery → Invoice (TRIGGERS_INVOICE)
- Invoice → Payment (SETTLED_BY)

**Key Insight:** Modeled both Order→Invoice AND Delivery→Invoice edges to capture that invoices can be triggered by deliveries (standard SAP pattern).

---

### Prompt 3 — LLM Prompting Strategy
**User:** "How do I design the prompt so the LLM generates correct SQL and stays on-topic?"

**Claude's Response Summary:**
- Include full schema with column names AND value enumerations (e.g., status values)
- Use two-stage: first generate SQL, then summarize results separately
- Use `<sql></sql>` tags for reliable extraction via string parsing
- Include explicit forbidden SQL keywords in the prompt
- Use `GUARDRAIL:` prefix convention for off-topic detection

**Implementation:** Adopted two-stage prompting. Stage 1 generates SQL with schema context. Stage 2 gets the actual result rows and generates natural language summary.

---

### Prompt 4 — Guardrails Design
**User:** "What are the layers of guardrails I need?"

**Claude's Response Summary:**
Three layers:
1. **Pre-filter regex** — fast, catches obvious off-topic (weather, jokes, coding tutorials)
2. **LLM instruction** — system prompt restricts to dataset domain
3. **SQL safety check** — blocks DDL/DML (DROP, DELETE, etc.)

**Key Debugging:** Initially the regex was too aggressive and blocked legitimate queries containing words like "calculate total". Refined to only block clear off-topic patterns.

---

### Prompt 5 — Graph Visualization
**User:** "Which visualization library should I use for the graph?"

**Claude's Response Summary:**
- Recommended D3.js force-directed graph for flexibility
- No npm install needed — can load from CDN
- Force simulation with collision detection prevents node overlap
- Zoom/pan via d3.zoom()

**Implementation:** Single HTML file using D3 v7 from CDN. No build step required.

---

### Prompt 6 — Debugging SQL Generation
**User:** "The LLM keeps generating wrong column names. How do I fix this?"

**Claude's Response Summary:**
- Add explicit column names to schema in system prompt (not just table names)
- Include sample values for categorical columns (status, payment_method, etc.)
- Add note about SQLite-specific syntax (e.g., date('now') not NOW())

**Fix Applied:** Updated `get_schema_description()` to include all column names and value enumerations for every table.

---

## Iteration Patterns

1. **Started simple** → Basic FastAPI + SQLite + single prompt
2. **Added guardrails** → Realized off-topic queries needed multiple layers
3. **Refined prompts** → Added value enumerations after seeing wrong SQL
4. **Performance** → Added node sampling (max 80) to keep D3 graph responsive
5. **UX polish** → Added SQL display so users can see what query was generated

---

## Architecture Decisions Summary

| Decision | Choice | Rationale |
|---|---|---|
| Database | SQLite | Zero-setup, sufficient for JOIN-based analytics |
| Graph library | NetworkX | In-memory, no server needed |
| Frontend | Single HTML + D3 | No build step, easy to deploy anywhere |
| LLM | Google Gemini | Free tier, reliable |
| Prompting | Two-stage | Cleaner separation of SQL gen vs summarization |
| Guardrails | 3-layer | Defense in depth: regex + LLM + SQL safety |
