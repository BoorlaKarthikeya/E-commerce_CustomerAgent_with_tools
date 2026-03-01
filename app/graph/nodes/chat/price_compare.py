"""Price compare node: MCP tools (Tavily) bound to LLM; tool-call loop; result in state['response']."""

import json
import logging
import os

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, ToolMessage
from app.graph.state import ChatState
from app.observability.logger import get_logger, log_structured
from app.prompts import load_prompt
from app.tool_platform import ToolLoader
from app.utils.config_loader import load_yaml

logger = get_logger(__name__)

_MAX_TOOL_ROUNDS = 5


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


def price_compare_node(state: ChatState, llm_config_path: str) -> dict:
    """
    Load MCP tools, bind to LLM, invoke with system prompt. On tool_calls, execute tools and re-invoke.
    Store final answer in state['response'].
    """
    trace_id = state.get("trace_id", "")
    user_message = (state.get("user_message") or "").strip()
    if not user_message:
        return {"response": "Please ask a question about comparing prices or finding deals."}

    tools = ToolLoader().load_all_tools(state=state)
    if not tools:
        log_structured(logger, "price_compare no tools", trace_id=trace_id, extra={"node": "price_compare"})
        return {"response": "Price comparison tools are not available right now."}

    try:
        model = _get_langchain_model(llm_config_path)
    except Exception as e:
        logger.exception("price_compare model load failed: %s", e)
        return {"response": "Unable to load the assistant for price comparison."}

    bound = model.bind_tools(tools)
    messages: list[BaseMessage] = [
        SystemMessage(content=load_prompt("price_compare")),
        HumanMessage(content=user_message),
    ]
    tool_map = {t.name: t for t in tools}

    for round_num in range(_MAX_TOOL_ROUNDS):
        log_structured(
            logger,
            "price_compare_llm_invoke",
            trace_id=trace_id,
            extra={"node": "price_compare", "round": round_num + 1},
        )
        response = bound.invoke(messages)
        if not hasattr(response, "tool_calls") or not response.tool_calls:
            final = (response.content or "").strip()
            log_structured(
                logger,
                "price_compare_completed",
                trace_id=trace_id,
                extra={"node": "price_compare", "tool_rounds": round_num},
            )
            return {"response": final or "I couldn't determine the best deal. Try asking with a specific product name."}

        log_structured(
            logger,
            "price_compare_tool_calls", 
            trace_id=trace_id,
            extra={"node": "price_compare", "count": len(response.tool_calls), "tools": [tc.get("name") for tc in response.tool_calls]},
        )
        messages.append(response)
        for tc in response.tool_calls:
            name = tc.get("name", "")
            args = tc.get("args") or {}
            tool_call_id = tc.get("id", "")
            tool = tool_map.get(name)
            if not tool:
                content = json.dumps({"error": f"Unknown tool: {name}"})
                log_structured(
                    logger,
                    "tool_response",
                    trace_id=trace_id,
                    level=logging.DEBUG,
                    extra={"node": "price_compare", "tool": name, "error": f"Unknown tool: {name}"},
                )
            else:
                try:
                    content = tool.invoke(args)
                    _preview = str(content)[:1000] + ("..." if len(str(content)) > 1000 else "")
                    log_structured(
                        logger,
                        "tool_response",
                        trace_id=trace_id,
                        level=logging.DEBUG,
                        extra={"node": "price_compare", "tool": name, "response": _preview, "response_length": len(str(content))},
                    )
                except Exception as e:
                    logger.exception("price_compare tool invoke failed: %s", e)
                    content = json.dumps({"error": str(e)})
                    log_structured(
                        logger,
                        "tool_response",
                        trace_id=trace_id,
                        level=logging.DEBUG,
                        extra={"node": "price_compare", "tool": name, "error": str(e)},
                    )
            messages.append(ToolMessage(content=content, tool_call_id=tool_call_id))

    # Hit round limit with tool_calls; do one more invoke to get final answer
    last = bound.invoke(messages)
    final = (last.content or "").strip() if hasattr(last, "content") else str(last).strip()
    return {"response": final or "I hit the limit of search steps. Try asking again with a specific product."}
