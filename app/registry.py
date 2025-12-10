
from typing import Callable, Dict, Any, Optional


class ToolRegistry:
    """
    Simple in-memory registry of tools (Python callables).

    Tools follow the convention:
        fn(state: dict) -> dict
    """

    def __init__(self) -> None:
        self._tools: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}

    def register(self, name: str, fn: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        self._tools[name] = fn

    def get(self, name: str) -> Optional[Callable[[Dict[str, Any]], Dict[str, Any]]]:
        return self._tools.get(name)

    def all_tools(self) -> Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]]:
        return dict(self._tools)


tool_registry = ToolRegistry()
