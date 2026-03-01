#!/usr/bin/env python3
"""Test MCP tools loading and invocation. Run: uv run python scripts/test_mcp_tools.py"""

import json
import sys

sys.path.insert(0, ".")

from app.tool_platform import ToolLoader


def main():
    print("Loading tools (MCP + python_tools)...")
    tools = ToolLoader().load_all_tools(state={"user_id": "1"})
    print(f"Loaded {len(tools)} tools: {[t.name for t in tools]}")

    # If we have MCP tools (e.g. from expense_tracker), try invoking list_expenses
    mcp_tools = [t for t in tools if t.name not in ("get_internal_recommendations", "tavily_search")]
    if mcp_tools:
        # Try list_expenses with date range
        test_tool = next((t for t in mcp_tools if t.name == "list_expenses"), mcp_tools[0])
        print(f"\nInvoking {test_tool.name}...")
        try:
            args = {"start_date": "2025-01-01", "end_date": "2025-12-31"} if test_tool.name == "list_expenses" else {}
            result = test_tool.invoke(args)
            print(f"Result: {result[:800] if isinstance(result, str) else result}...")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("\nNo MCP tools loaded (only python_tools). Check mcp_session_established in logs.")


if __name__ == "__main__":
    main()
