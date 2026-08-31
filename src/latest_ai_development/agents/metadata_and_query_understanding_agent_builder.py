from __future__ import annotations

from typing import Any

from langchain.agents import create_agent
from langchain_core.tools import BaseTool

from latest_ai_development.config.settings import get_stages_config
from latest_ai_development.llm.llm_factory import get_fallback_llms, get_llm
from latest_ai_development.llm.model_attempt_logging import (
    LoggedModelFallbackMiddleware,
    ModelAttemptLoggingMiddleware,
    get_model_attempts,
)
from latest_ai_development.prompts.prompt_builder import (
    build_agent_system_prompt,
    build_metadata_and_query_understanding_user_prompt,
)
from latest_ai_development.tools.tool_registry import get_tools


def _select_tools(stage_cfg: dict[str, Any]) -> list[BaseTool]:
    configured = stage_cfg.get("tool_names") or []
    if not configured:
        return []

    desired = {name.strip() for name in configured if isinstance(name, str) and name.strip()}
    return [tool for tool in get_tools() if tool.name in desired]


def build_metadata_and_query_understanding_agent():
    stages_cfg = get_stages_config()
    stage_cfg = stages_cfg.get("metadata_and_query_understanding_agent")

    if not stage_cfg:
        raise ValueError("Missing 'metadata_and_query_understanding_agent' configuration in stages.yaml")

    tools = _select_tools(stage_cfg)
    system_prompt = build_agent_system_prompt(stage_cfg)
    model_config = stage_cfg.get("model")
    primary_attempt, fallback_attempts = get_model_attempts("metadata_and_query_understanding_agent", model_config)
    primary_llm = get_llm(model_config, section="primary")
    fallback_llms = get_fallback_llms(model_config)

    middleware = []
    if fallback_llms:
        middleware.append(
            LoggedModelFallbackMiddleware(
                primary_attempt,
                fallback_attempts,
                fallback_llms[0],
                *fallback_llms[1:],
            )
        )
    else:
        middleware.append(ModelAttemptLoggingMiddleware(primary_attempt))

    return create_agent(
        model=primary_llm,
        tools=tools,
        system_prompt=system_prompt,
        middleware=middleware,
        name="metadata_and_query_understanding_agent",
    )


def extract_final_message_text(result: dict[str, Any]) -> str:
    messages = result.get("messages") or []
    if not messages:
        return ""

    message = messages[-1]
    content_blocks = getattr(message, "content_blocks", None)
    if content_blocks:
        return _content_blocks_to_text(content_blocks)

    content = getattr(message, "content", message)
    return _content_to_text(content)


def _content_blocks_to_text(blocks: list[Any]) -> str:
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, dict):
            text = block.get("text") or block.get("content")
            if text:
                parts.append(str(text))
        elif isinstance(block, str):
            parts.append(block)
    return "\n".join(parts).strip()


def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return _content_blocks_to_text(content)

    if content is None:
        return ""

    return str(content)
