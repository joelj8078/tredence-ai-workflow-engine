
# Minimal Agent Workflow Engine (Tredence AI Engineering Assignment)

This repository contains a small but complete backend implementation of a
workflow/graph engine, built with **FastAPI** and plain **Python** functions
as tools. It is designed specifically for the Tredence AI Engineering Intern
assignment.

The focus is on **clarity**, **correctness**, and **clean structure**, rather
than on lots of features.

---

## Features

- 🧠 **Graph / Workflow Engine**
  - Nodes = Python tools (functions) that read & modify a shared `state` dict.
  - State flows from node to node and is updated after every step.
  - Edges define the default next node: `node_name -> next_node_name`.
  - Basic **branching**: a node can return `"next_node"` in its result dict to jump to a different node.
  - **Looping**: branch back to a previous node (e.g. for iterative refinement) until a condition is met.
  - Safety limit on maximum number of steps to avoid infinite loops.

- 🧰 **Tool Registry**
  - Simple in-memory registry of tools (`name -> callable`).
  - Tools follow the convention `fn(state: dict) -> dict`.
  - Supports both sync and async tools.

- ⚙️ **FastAPI Endpoints**
  - `POST /graph/create` – create a new workflow graph.
  - `POST /graph/run` – run a graph end-to-end.
  - `GET /graph/state/{run_id}` – inspect the result and log of a previous run.

- 🧪 **Sample Workflow Implemented**
  - **Option A: Code Review Mini-Agent** (from the assignment)
    1. Extract functions
    2. Check complexity
    3. Detect basic issues
    4. Suggest improvements
    5. Loop until `quality_score >= threshold`

---

## Project Structure

```text
/app
  __init__.py
  engine.py      # core workflow engine
  registry.py    # simple tool registry
  workflows.py   # Code Review Mini-Agent tools + graph registration
  models.py      # Pydantic models for API requests/responses
  main.py        # FastAPI app & endpoints
```

---

## How to Run

1. **Create a virtual environment (optional but recommended)**

```bash
python -m venv .venv
source .venv/bin/activate   # Linux / macOS
# .venv\Scripts\activate    # Windows
```

2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Run the FastAPI app**

From the project root (where this README lives):

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

4. **Open the interactive docs**

FastAPI will expose Swagger UI at:

- http://127.0.0.1:8000/docs

---

## Example: Code Review Workflow

On startup, the application automatically:

- Registers tools for the **Code Review Mini-Agent**.
- Creates a graph with `graph_id = "code_review"`.

So you can immediately run it with a single request.

### 1. Run the sample graph

`POST /graph/run`

Example JSON body:

```json
{
  "graph_id": "code_review",
  "initial_state": {
    "code": "def add(a, b):\n    return a + b\n\ndef sub(a, b):\n    return a - b\n",
    "threshold": 0.8
  }
}
```

What happens internally:

1. `extract_functions` parses the code and finds function definitions.
2. `check_complexity` computes a simple complexity score.
3. `detect_issues` derives a number of "issues" from complexity.
4. `suggest_improvements` creates human-readable tips.
5. `evaluate_quality` calculates `quality_score` in [0, 1] and:
   - If `quality_score >= threshold` (default 0.8), finishes.
   - Otherwise, simulates fixing an issue and loops back to `detect_issues`
     by returning `{"next_node": "detect_issues"}`.

The response will look like:

```json
{
  "run_id": "run_1",
  "final_state": {
    "...": "updated shared state including quality_score, suggestions, etc."
  },
  "log": [
    {
      "step": "extract_functions",
      "tool": "extract_functions",
      "result": { "...": "partial state after this step" },
      "next_node": null
    },
    {
      "step": "check_complexity",
      "tool": "check_complexity",
      "result": { "...": "..." },
      "next_node": null
    }
    // etc...
  ]
}
```

### 2. Inspect a previous run

Use the `run_id` from the response above:

`GET /graph/state/{run_id}`

Example:

```bash
curl http://127.0.0.1:8000/graph/state/run_1
```

---

## Creating Your Own Graphs

You can register custom tools (functions) and then create graphs dynamically.

### 1. Register a tool (example sketch)

Right now, tools are registered in code (in `workflows.py`). It is easy to
extend this to allow registration via an API:

```python
from app.registry import tool_registry

def my_custom_tool(state: dict) -> dict:
    # ...do something...
    return {"foo": "bar"}

tool_registry.register("my_custom_tool", my_custom_tool)
```

### 2. Create a graph using the registered tools

`POST /graph/create`

Example body:

```json
{
  "graph_id": "my_graph",
  "nodes": {
    "step1": "my_custom_tool"
  },
  "edges": {
    "step1": null
  },
  "start_node": "step1"
}
```

After that, you can run this graph via `POST /graph/run`.

---

## What I Would Improve With More Time

If I had more time, I would:

1. **Persistence Layer**
   - Replace in-memory storage of graphs and runs with a small SQLite database
     (via SQLModel or SQLAlchemy) so graphs/runs survive process restarts.

2. **Async & Background Execution**
   - Allow long-running steps to run as background tasks.
   - Expose an endpoint to start a run and then poll its status.

3. **WebSocket Log Streaming (Optional Nice-to-Have)**
   - Provide a `/ws` endpoint that streams log entries in real-time as each
     node completes, useful for UI dashboards.

4. **Validation & Typing of State**
   - Use Pydantic models to represent state more rigorously per workflow.
   - Validate required keys for each node, failing fast with clear errors.

5. **Richer Graph Semantics**
   - Support multiple start nodes or subgraphs.
   - Allow fan-out (one node to multiple successors) and merges.

6. **Better Observability**
   - Add structured logging and correlation IDs per run.
   - Simple metrics: number of runs, average steps per run, etc.

Even in its current form, the engine shows the core ideas of
**state → transitions → loops** and provides clean, testable building blocks
for agent-like workflows.
