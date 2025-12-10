
from __future__ import annotations

from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class GraphCreateRequest(BaseModel):
    """
    Request body for POST /graph/create

    'nodes' maps node_name -> tool_name (function id in the registry).
    'edges' maps node_name -> next_node_name or null (to end).
    """
    graph_id: str = Field(..., description="Unique identifier for the graph")
    nodes: Dict[str, str] = Field(
        ..., description="Mapping: node_name -> tool_name (registered in the tool registry)."
    )
    edges: Dict[str, Optional[str]] = Field(
        ..., description="Mapping: node_name -> next node name or null to end."
    )
    start_node: Optional[str] = Field(
        None,
        description="Optional explicit start node. Defaults to first key in 'nodes'.",
    )


class GraphCreateResponse(BaseModel):
    graph_id: str


class GraphRunRequest(BaseModel):
    """
    Request body for POST /graph/run
    """
    graph_id: str
    initial_state: Dict[str, Any] = Field(
        default_factory=dict,
        description="Initial shared state passed into the workflow."
    )


class GraphRunResponse(BaseModel):
    run_id: str
    final_state: Dict[str, Any]
    log: Any


class GraphStateResponse(BaseModel):
    run_id: str
    graph_id: str
    final_state: Dict[str, Any]
    log: Any
