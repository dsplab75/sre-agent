# ---------------------------------------------------------------------------
# Raw MCP caller — thin bridge to the actual MCP transport
# ---------------------------------------------------------------------------
import os
from typing import Any


def _local_fallback_enabled() -> bool:
    value = os.getenv("MCP_ENABLE_LOCAL_FALLBACK", "true").strip().lower()
    return value not in {"0", "false", "no", "off"}


def _call_mcp(tool_name: str, **kwargs: Any) -> Any:
    """
    Invoke an SRE Guardian MCP tool by name.

    In production this resolves to the MCP client transport bound at startup
    (e.g. via FastMCP, LangChain MCP adapters, or the Anthropic tool_use API).
    The import is deferred so the module can be imported without a live server.
    """
    # Attempt to use a registered MCP client if available at runtime.
    # Frameworks like FastMCP or custom harnesses inject this.
    try:
        from _mcp_runtime import call  # type: ignore[import]

        return call(f"sre_guardian:{tool_name}", **kwargs)
    except ImportError:
        pass

    # Fallback: call tool functions bound directly in local scope
    # (pattern used in Claude tool-use environments).
    try:
        import importlib

        mod = importlib.import_module("_sre_guardian_bindings")  # type: ignore[import]
        fn = getattr(mod, tool_name)
        return fn(**kwargs)
    except (ImportError, AttributeError):
        if not _local_fallback_enabled():
            raise

    # Last fallback: local scenario-backed sample bindings.
    from utils.local_sre_guardian_bindings import call_tool

    return call_tool(tool_name, **kwargs)
