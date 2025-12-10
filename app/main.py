
from __future__ import annotations

from typing import Any, Dict

from fastapi import FastAPI, HTTPException

from fastapi import BackgroundTasks
import asyncio

from .engine import WorkflowEngine
from .models import (
    GraphCreateRequest,
    GraphCreateResponse,
    GraphRunRequest,
    GraphRunResponse,
    GraphStateResponse,
)
from .workflows import register_code_review_tools, register_code_review_graph

app = FastAPI(
    title="Minimal Agent Workflow Engine",
    description=(
        "A small LangGraph-like backend for the Tredence AI Engineering Intern assignment. "
        "Supports graphs of Python tools, branching, and loops."
    ),
    version="0.1.0",
)

# Single engine instance for this process
engine = WorkflowEngine()


@app.on_event("startup")
def startup_event() -> None:
    """
    On startup, register the sample Code Review workflow so it is ready to use
    without any /graph/create call.
    """
    register_code_review_tools()
    register_code_review_graph(engine)


# ---------------- Graph APIs ----------------


@app.post("/graph/create", response_model=GraphCreateResponse)
def create_graph(req: GraphCreateRequest) -> GraphCreateResponse:
    """
    Create a new workflow graph.

    This endpoint is generic: the caller specifies which tool each node uses.
    Tools must already be registered in the ToolRegistry.
    """
    try:
        engine.create_graph(
            graph_id=req.graph_id,
            nodes=req.nodes,
            edges=req.edges,
            start_node=req.start_node,
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    return GraphCreateResponse(graph_id=req.graph_id)


@app.post("/graph/run", response_model=GraphRunResponse)
async def run_graph(req: GraphRunRequest) -> GraphRunResponse:
    """
    Run a graph by ID from its configured start node.

    For the sample workflow, you can directly call this with:
        {
            "graph_id": "code_review",
            "initial_state": {
                "code": "... your python code ...",
                "threshold": 0.8   # optional
            }
        }
    """
    try:
        run_result: Dict[str, Any] = await engine.run_graph(
            graph_id=req.graph_id, initial_state=req.initial_state
        )
    except KeyError as ke:
        raise HTTPException(status_code=404, detail=str(ke))
    except (ValueError, RuntimeError) as e:
        raise HTTPException(status_code=400, detail=str(e))

    return GraphRunResponse(**run_result)

@app.post("/graph/run_async")
def run_graph_async(req: GraphRunRequest, background_tasks: BackgroundTasks):
    """
    Start a graph run in background and return a run_id immediately.
    The actual execution updates the run state in engine.runs when complete.
    """
    # Create placeholder run id
    run_id = engine.create_run_placeholder(graph_id=req.graph_id, initial_state=req.initial_state)

    # Background worker function
    def _worker(graph_id: str, initial_state: Dict[str, Any], run_id: str):
        try:
            # Run the async graph in a fresh event loop in the background thread
            # engine.run_graph will update engine.runs when done
            asyncio.run(engine.run_graph(graph_id=graph_id, initial_state=initial_state, run_id=run_id))
        except Exception as e:
            # store error info
            engine.runs[run_id] = {
                "graph_id": graph_id,
                "final_state": initial_state,
                "log": [{"error": str(e)}],
                "status": "failed",
            }

    background_tasks.add_task(_worker, req.graph_id, req.initial_state, run_id)
    return {"run_id": run_id}


@app.get("/graph/state/{run_id}", response_model=GraphStateResponse)
def get_graph_state(run_id: str) -> GraphStateResponse:
    """
    Inspect the state and execution log of a previous run.
    """
    run_state = engine.get_run_state(run_id)
    if run_state is None:
        raise HTTPException(status_code=404, detail=f"Unknown run_id '{run_id}'")

    return GraphStateResponse(
        run_id=run_id,
        graph_id=run_state["graph_id"],
        final_state=run_state["final_state"],
        log=run_state["log"],
    )
