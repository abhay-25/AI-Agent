# Multi-Agent AI Orchestrator

A proof-of-concept multi-agent system powered by **Azure OpenAI (GPT-4.1)** and **LangGraph**. An LLM-based planner routes each query to the right specialist agent — or chains multiple agents together when a task needs both data retrieval and calculation.

---

## Architecture

```
User Query
    │
    ▼
┌─────────────────────────────────┐
│         LLM Planner             │  decides which agents to run and in what order
└────────────────┬────────────────┘
                 │ plan: e.g. ["data", "calculator"]
    ┌────────────┼─────────────────────┐
    ▼            ▼                     ▼
Greeting      Data Agent        Calculator Agent
 Agent       (LangGraph)          (LangGraph)
(LangGraph)   ┌────────┐          ┌──────────┐
              │GetTables│          │  Stats   │
              │GetSchema│          │Calculator│
              │ GetData │          └──────────┘
              └────────┘
    │            │                     │
    └────────────┴─────────────────────┘
                 │ response + steps
    ┌────────────▼────────────┐
    │      FastAPI Backend     │  POST /api/query
    └────────────┬────────────┘
                 │
    ┌────────────▼────────────┐
    │  Streamlit UI  │  HTML  │  two frontend options
    └─────────────────────────┘
```

---

## Agents

| Agent | Route Key | Handles |
|---|---|---|
| **Greeting Agent** | `greeting` | Greetings, small talk, farewells |
| **Data Agent** | `data` | Tables, schemas, database rows |
| **Calculator Agent** | `calculator` | Sum, avg, mean, median, mode |

The planner can chain agents — e.g. a query like *"get all sales data and calculate the average amount"* runs `data → calculator`, passing the data agent's output as context to the calculator.

---

## Project Structure

```
poc/
├── api.py                  # FastAPI backend
├── app.py                  # Streamlit frontend
├── config.py               # Azure OpenAI LLM setup
├── orchestrator.py         # LLM planner + agent runner + chaining
├── requirements.txt
├── .env                    # Azure OpenAI credentials (not committed)
├── static/
│   └── index.html          # Standalone HTML/JS chat frontend
├── agents/
│   ├── greeting_agent.py
│   ├── data_agent.py
│   └── calculator_agent.py
└── tools/
    ├── greeting_tools.py
    ├── data_tools.py
    └── calculator_tools.py
```

---

## Setup

### 1. Create and activate virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

> **Corporate proxy / Artifactory**: add `--trusted-host <your-host>` if you hit SSL errors.

### 3. Configure Azure OpenAI

Create a `.env` file in the project root:

```env
AZURE_OPENAI_ENDPOINT=https://<your-resource>.openai.azure.com/
AZURE_OPENAI_KEY=<your-api-key>
AZURE_OPENAI_DEPLOYMENT=gpt-4.1
AZURE_OPENAI_API_VERSION=2024-12-01-preview
```

---

## Running

### FastAPI backend

```bash
.venv\Scripts\uvicorn api:app --reload --port 8000
```

The API is available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

### Streamlit frontend

```bash
.venv\Scripts\streamlit run app.py
```

Opens at `http://localhost:8501`.

### HTML frontend

Open `http://localhost:8000` in your browser (served directly by FastAPI).

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/agents` | List all registered agents |
| `POST` | `/api/query` | Auto-route query via LLM planner |
| `POST` | `/api/agents/data` | Call Data Agent directly |
| `POST` | `/api/agents/calculator` | Call Calculator Agent directly |
| `GET` | `/` | Serve HTML chat frontend |

### Request / Response

**POST** `/api/query`

```json
// Request
{ "query": "get all sales data and calculate the average amount" }

// Response
{
  "response": "The average sales amount is 200.0.",
  "agent": "Data Agent -> Calculator Agent",
  "duration_ms": 3420,
  "steps": [
    "[Data Agent] Tool call -> get_tables  args={}",
    "[Data Agent] Tool result <- get_tables  ->  [\"sales\"]",
    "[Data Agent] Tool call -> get_data  args={\"table\": \"sales\"}",
    "[Data Agent] Tool result <- get_data  ->  [{...}]",
    "[Calculator Agent] Tool call -> calculate_stats  args={\"numbers\": \"100,200,300\"}",
    "[Calculator Agent] Tool result <- calculate_stats  ->  {\"sum\": 600, \"avg\": 200.0, ...}"
  ]
}
```

---

## Adding a New Agent

1. **Create the tool(s)** in `tools/your_tools.py` using `@tool` from `langchain_core.tools`.
2. **Create the agent** in `agents/your_agent.py` using `create_agent(model, tools, system_prompt)`.
3. **Register it** in `orchestrator.py` — add an entry to the `AGENTS` dict and a rule to the planner prompt.

The new agent appears automatically in `/api/agents` and both frontends.

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | Azure OpenAI GPT-4.1 |
| Agent framework | LangGraph (`create_react_agent`) |
| LLM integration | `langchain-openai`, `langchain-community` |
| Backend API | FastAPI + Uvicorn |
| Streamlit UI | Streamlit |
| HTML UI | Vanilla HTML / CSS / JS |
