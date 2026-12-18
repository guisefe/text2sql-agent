# Text2SQL Agent — ERP

Ask a question in Portuguese about customers, products or orders. The FastAPI service checks a model-generated query against a single-table policy before executing it on a local SQLite demo.

## What the tests establish

Local Python 3.12 run with a simulated provider: **56 tests passed, 89.18% statement coverage**. The original suite had 54 tests. The [cache test](tests/test_llm_service.py) checks that repeated requests report zero additional inference time. The [retry test](tests/test_integration.py) uses synthetic durations of 12 and 7 ms and expects 19 ms total. These checks establish accounting behavior. Live model accuracy, token cost and latency remain unmeasured.

Run `python -m pytest -q --cov=app --cov-fail-under=85` after installation. The cache flag means all SQL generation attempts for the request came from cache. SQL execution time covers the final successful statement.

## Safety contract

The model is never trusted to decide whether its SQL may run.

The validator currently allows only:

- one `SELECT` statement;
- one table from the approved schema;
- known columns and allowlisted functions;
- safe literals and supported read-only clauses.

It rejects, among other cases:

- `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`;
- multiple statements and SQL comments;
- unknown tables/columns;
- `UNION`, JOINs and subqueries;
- dangerous SQLite-specific operations/functions included in the deny checks.

String literals are then converted to SQLAlchemy bind parameters before execution.

A good way to summarize the design:

> Prompting is guidance. Validation is enforcement.

---

## Demo domain

The included SQLite database models a small commercial ERP module:

| Table | Purpose | Example questions |
|---|---|---|
| `clientes` | customer registry, location, segment and active status | “Liste os clientes ativos” |
| `produtos` | product/service catalog, price and stock | “Qual o produto mais caro?” |
| `pedidos` | order value, quantity, status and date | “Qual o valor total dos pedidos aprovados?” |

Model-facing descriptions live in `app/database/schema.json`; executable DDL and seed data live in `app/database/schema.sql`.

---

## Example requests



### 1. Happy path

```json
{
  "query": "Liste os clientes ativos"
}
```

What to show:

- schema gate accepts the ERP question;
- LLM generates SQL;
- validator approves;
- executor returns rows.

### 2. Aggregation

```json
{
  "query": "Qual o valor total dos pedidos aprovados?"
}
```

What to show:

- the model maps natural language to `SUM(valor_total)`;
- the response includes SQL, rows and latency metrics.

### 3. Guardrail

```json
{
  "query": "Qual a capital do Brasil?"
}
```

What to show:

- the system refuses before calling the LLM;
- the project demonstrates safe failure, not only successful generation.

---

## Quick start

### 1. Install

```bash
git clone https://github.com/guisefe/text2sql-agent.git
cd text2sql-agent
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

### 2. Configure Groq

```bash
cp .env.example .env
```

Set your key in `.env`:

```text
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.1-8b-instant
```

The API can start without a key so `/health` remains available, but `/query` will return HTTP 503 until the LLM is configured.

### 3. Run

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open the interactive API documentation at `http://localhost:8000/docs`.

---

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/query` | generate, validate and execute read-only SQL |
| `GET` | `/schema` | inspect the metadata supplied to the agent |
| `GET` | `/health` | liveness plus model/configuration status |

A successful `/query` response includes:

- generated SQL;
- result rows;
- row count;
- cache state;
- LLM latency;
- SQL execution latency;
- total request latency.

---

## Engineering structure

```text
app/
├── main.py                 API orchestration and bounded retry
├── config.py               environment configuration
├── database/
│   ├── connection.py       SQLAlchemy engine + demo initialization
│   ├── schema.json         model-facing schema metadata
│   └── schema.sql          SQLite DDL + seed data
├── models/                 request/response contracts
├── services/
│   ├── llm_service.py      Groq boundary + cache
│   ├── prompt_builder.py   schema-aware few-shot prompt
│   └── sql_executor.py     validation + parameterized execution
└── validators/
    └── sql_validator.py    deterministic SQL safety policy

tests/                      unit + API integration tests
```

---

## Quality

CI runs on **Python 3.11 and 3.12** and performs:

```bash
ruff check app tests
pytest -v --cov=app --cov-report=term-missing --cov-fail-under=85
```

The current demo baseline has **56 automated tests** and maintains an **85% minimum application coverage gate**.

---

## Docker

```bash
docker compose up --build
```

The container exposes port `8000` and includes a `/health` healthcheck.

---

## Intentional limitations

This is a bounded demo, not a production database gateway.

| Current limitation | Production evolution |
|---|---|
| one-table SQL only | relationship metadata, JOIN policy and stronger AST validation |
| SQLite demo storage | PostgreSQL read replica and read-only database role |
| no authentication/authorization | JWT/API key auth, RBAC and tenant isolation |
| lexical schema gate | domain classifier or embedding-based table selection |
| one LLM provider | provider interface with fallback and cost routing |
| basic metrics | request tracing, token cost, accuracy evals and dashboards |

These are treated as engineering boundaries, not hidden behind production claims. See [Technical Documentation](TECHNICAL_DOCUMENTATION.md), [Design Decisions](DECISIONS.md), [Architecture Notes](docs/architecture.md) and [Interview Mini Deck](docs/interview-mini-deck.md) for the rationale and presentation path.

---

## License

MIT © Guilherme Senis Fernandes
