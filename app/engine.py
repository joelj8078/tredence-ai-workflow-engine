
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, Optional, List

from .registry import tool_registry


@dataclass
class Graph:
    """Represents a simple workflow graph."""
    nodes: Dict[str, str]  # node_name -> tool_name
    edges: Dict[str, Optional[str]]  # node_name -> next_node_name (or None)
    start_node: Optional[str] = None


class WorkflowEngine:
    """
    Minimal workflow / graph engine.

    - Nodes: Python functions (tools) that read & modify a shared state dict.
    - State: Shared dict flowing between nodes.
    - Edges: node_name -> next node_name.
    - Branching: a node can return {"next_node": "some_node"} to override edge.
    - Looping: branch back to an earlier node (e.g. "evaluate_quality" -> "detect_issues").
    """

    def __init__(self, max_steps: int = 100):
        self.graphs: Dict[str, Graph] = {}
        self.runs: Dict[str, Dict[str, Any]] = {}
        self._max_steps = max_steps

    # ---------------- Graph management ----------------

    def create_graph(
        self,
        graph_id: str,
        nodes: Dict[str, str],
        edges: Dict[str, Optional[str]],
        start_node: Optional[str] = None,
    ) -> None:
        if not nodes:
            raise ValueError("Graph must define at least one node")

        if start_node is None:
            # default: first key in nodes
            start_node = next(iter(nodes.keys()))

        if start_node not in nodes:
            raise ValueError("start_node must be one of the node names")

        self.graphs[graph_id] = Graph(nodes=nodes, edges=edges, start_node=start_node)

    # ---------------- Execution helpers ----------------

    async def _call_tool(self, tool_name: str, state: Dict[str, Any]) -> Dict[str, Any]:
        fn = tool_registry.get(tool_name)
        if fn is None:
            raise ValueError(f"Tool '{tool_name}' is not registered")

        # Support both sync and async tools
        if asyncio.iscoroutinefunction(fn):
            result = await fn(state)
        else:
            # run sync function in thread if event loop already running
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(None, fn, state)

        if result is None:
            return {}
        if not isinstance(result, dict):
            raise ValueError(f"Tool '{tool_name}' must return a dict, got {type(result)}")
        return result

        # ---------------- Run graph ----------------

        def create_run_placeholder(self, graph_id: str, initial_state: Dict[str, Any]) -> str:
            """Reserve a run_id and store a placeholder run record. Returns run_id."""
            run_id = f"run_{len(self.runs) + 1}"
            self.runs[run_id] = {
                "graph_id": graph_id,
                "final_state": initial_state.copy() if isinstance(initial_state, dict) else {},
                "log": [],
                "status": "pending",
            }
            return run_id

        async def run_graph(
            self,
            graph_id: str,
            initial_state: Dict[str, Any],
            run_id: Optional[str] = None,
        ) -> Dict[str, Any]:
            """
            Run the given graph from its start node until completion.

            If run_id is provided, the engine will use it (useful for background runs
            where the run_id was reserved prior to execution).
            """
            if graph_id not in self.graphs:
                raise KeyError(f"Unknown graph_id '{graph_id}'")

            graph = self.graphs[graph_id]

            # generate or use reserved run_id; mark running when using reserved id
            if run_id is None:
                run_id = f"run_{len(self.runs) + 1}"
            else:
                self.runs.setdefault(run_id, {})
                self.runs[run_id]["status"] = "running"

            state: Dict[str, Any] = dict(initial_state)  # copy
            log: List[Dict[str, Any]] = []

            current_node = graph.start_node
            steps = 0

            while current_node is not None:
                if steps >= self._max_steps:
                    # mark as failed
                    self.runs[run_id] = {
                        "graph_id": graph_id,
                        "final_state": state,
                        "log": log + [{"error": "max_steps_exceeded"}],
                        "status": "failed",
                    }
                    raise RuntimeError("Max steps exceeded – possible infinite loop")

                tool_name = graph.nodes.get(current_node)
                if tool_name is None:
                    raise KeyError(f"Node '{current_node}' not found in graph")

                # Execute node
                result = await self._call_tool(tool_name, state)

                # Derive next node from result if present (branching)
                next_node_from_result = result.get("next_node") or result.get("next")

                # We'll not merge control keys like "next_node" into state
                state_updates = {k: v for k, v in result.items() if k not in {"next", "next_node"}}
                state.update(state_updates)

                # log snapshot (shallow copy of state updates for readability)
                log.append(
                    {
                        "step": current_node,
                        "tool": tool_name,
                        "result": state_updates,
                        "next_node": next_node_from_result,
                    }
                )

                # Decide next node (branching overrides edges)
                if next_node_from_result is not None:
                    current_node = next_node_from_result
                else:
                    current_node = graph.edges.get(current_node)

                steps += 1

            # Store run metadata and mark completed
            run_record = {
                "graph_id": graph_id,
                "final_state": state,
                "log": log,
                "status": "completed",
            }
            self.runs[run_id] = run_record

            return {
                "run_id": run_id,
                "final_state": state,
                "log": log,
            }


    # ---------------- Run introspection ----------------

    def get_run_state(self, run_id: str) -> Optional[Dict[str, Any]]:
        return self.runs.get(run_id)
