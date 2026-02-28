"""Reasoning node: multi-tool orchestration (get_internal_recommendations + MCP tools). Tool-call loop until no more tools."""

import json
import os

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import StructuredTool
from pydantic import BaseModel

from app.graph.state import ChatState
from app.mcp.client import McpClient
from app.observability.logger import get_logger, log_structured
from app.tools.recommendation_tool_runtime import get_internal_recommendations
from app.utils.config_loader import load_yaml

logger = get_logger(__name__)

REASONING_SYSTEM_PROMPT = """You are an intelligent shopping assistant.

You have access to two tools:

get_internal_recommendations
Use this to retrieve products from our own store database.

tavily_search
Use this to search the web for external prices and deals.

When the user asks for:
product suggestions → call get_internal_recommendations
price comparison → call tavily_search
general recommendation → call get_internal_recommendations
"best deal" → call BOTH tools

If both tools are relevant:
Call them sequentially.
Compare results.
Present internal store options separately from external deals.
Clearly label:
"From Our Store:"
"From Other Websites:"

Never fabricate prices.
Only use tool results.

If no tool is needed, respond directly.

This is explicit orchestration guidance."""

_MAX_TOOL_ROUNDS = 8


def _get_langchain_model(config_path: str):
    """Build LangChain chat model from llm.yaml for tool binding."""
    config = load_yaml(config_path)
    active = config.get("active_provider", "ollama")
    llm_config = config.get("llm", {}).get(active, {})
    if active == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=llm_config.get("model_name", "gpt-oss:20b"),
            base_url=llm_config.get("base_url", "http://localhost:11434").rstrip("/"),
            temperature=float(llm_config.get("temperature", 0)),
        )
    if active == "openai":
        from langchain_openai import ChatOpenAI
        api_key = llm_config.get("api_key") or os.environ.get("OPENAI_API_KEY")
        return ChatOpenAI(
            model=llm_config.get("model_name", "gpt-4o"),
            temperature=float(llm_config.get("temperature", 0)),
            api_key=api_key,
            base_url=llm_config.get("base_url"),
        )
    raise ValueError(f"Unsupported provider for tools: {active}")


class GetInternalRecommendationsInput(BaseModel):
    order_id: str | None = None


def reasoning_node(state: ChatState, llm_config_path: str) -> dict:
    """
    Combine get_internal_recommendations (bound to user_id) + MCP tools. Bind to LLM with orchestration prompt.
    Loop: invoke → if tool_calls → execute each tool → append ToolMessage → invoke again; repeat until no tool_calls.
    Set state["response"] to final answer.
    """
    trace_id = state.get("trace_id", "")
    user_message = (state.get("user_message") or "").strip()
    user_id = state.get("user_id") or ""

    if not user_message:
        return {"response": "Please ask a question about recommendations or price comparison."}

    tools: list = []
    # Internal tool: bound to current user_id
    def _internal_recommendations(order_id: str | None = None) -> str:
        result = get_internal_recommendations(user_id, order_id)
        return json.dumps(result)

    tools.append(StructuredTool.from_function(
        name="get_internal_recommendations",
        description="Retrieve product recommendations from our store database. Pass order_id (optional) for 'similar to order X'; omit for general recommendations based on purchase history.",
        func=_internal_recommendations,
        args_schema=GetInternalRecommendationsInput,
    ))
    mcp_tools = McpClient().get_structured_tools()
    tools.extend(mcp_tools)
    if not tools:
        log_structured(logger, "reasoning_node no tools", trace_id=trace_id, extra={"node": "reasoning"})
        return {"response": "Tools are not available right now."}

    try:
        model = _get_langchain_model(llm_config_path)
    except Exception as e:
        logger.exception("reasoning_node model load failed: %s", e)
        return {"response": "Unable to load the assistant."}

    bound = model.bind_tools(tools)
    messages: list[BaseMessage] = [
        SystemMessage(content=REASONING_SYSTEM_PROMPT),
        HumanMessage(content=user_message),
    ]
    tool_map = {t.name: t for t in tools}

    for round_num in range(_MAX_TOOL_ROUNDS):
        log_structured(
            logger,
            "reasoning_llm_invoke",
            trace_id=trace_id,
            extra={"node": "reasoning", "round": round_num + 1},
        )
        response = bound.invoke(messages)
        if not hasattr(response, "tool_calls") or not response.tool_calls:
            final = (response.content or "").strip()
            log_structured(
                logger,
                "reasoning_completed",
                trace_id=trace_id,
                extra={"node": "reasoning", "tool_rounds": round_num},
            )
            return {"response": final or "I couldn't generate a response. Try rephrasing."}

        log_structured(
            logger,
            "reasoning_tool_calls",
            trace_id=trace_id,
            extra={"node": "reasoning", "count": len(response.tool_calls), "tools": [tc.get("name") for tc in response.tool_calls]},
        )
        messages.append(response)
        for tc in response.tool_calls:
            name = tc.get("name", "")
            args = tc.get("args") or {}
            tool_call_id = tc.get("id", "")
            tool = tool_map.get(name)
            if not tool:
                content = json.dumps({"error": f"Unknown tool: {name}"})
            else:
                try:
                    content = tool.invoke(args)
                except Exception as e:
                    logger.exception("reasoning_node tool invoke failed: %s", e)
                    content = json.dumps({"error": str(e)})
            messages.append(ToolMessage(content=content, tool_call_id=tool_call_id))

    last = bound.invoke(messages)
    final = (last.content or "").strip() if hasattr(last, "content") else str(last).strip()
    return {"response": final or "I hit the limit of tool steps. Please try a shorter question."}
