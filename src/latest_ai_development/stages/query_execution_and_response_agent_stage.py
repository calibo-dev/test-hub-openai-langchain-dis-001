from __future__ import annotations

import logging
import time
from typing import Any

from latest_ai_development.agents.query_execution_and_response_agent_builder import (
    build_query_execution_and_response_agent,
    extract_final_message_text,
)
from latest_ai_development.config.settings import get_stages_config
from latest_ai_development.prompts.prompt_builder import (
    build_query_execution_and_response_user_prompt,
)
from latest_ai_development.stages.base_stage import BaseStage

logger = logging.getLogger(__name__)


class QueryExecutionAndResponseAgentStage(BaseStage):
    component_name = "query_execution_and_response_agent"

    def __init__(self) -> None:
        self.agent = build_query_execution_and_response_agent()
        self.stage_cfg = get_stages_config()[self.component_name]

    def invoke(self, inputs: dict[str, Any]) -> dict[str, Any]:
        missing = [
            key
            for key in [
                "validated_sql_query",
                "unsupported_query_flag",
                "latest_ak_country_metadata",
            ]
            if key not in inputs
        ]
        if missing:
            raise ValueError(f"Missing required inputs for {self.component_name}: {', '.join(missing)}")

        flow_run_id = str(inputs.get("flow_run_id") or "unknown").strip() or "unknown"
        logger.debug(
            "Execution stage started | flow_run_id=%s | component=%s | sql=%s | unsupported=%s",
            flow_run_id,
            self.component_name,
            inputs.get("validated_sql_query"),
            inputs.get("unsupported_query_flag"),
        )

        started_at = time.perf_counter()
        try:
            user_prompt = build_query_execution_and_response_user_prompt(self.stage_cfg, inputs)
            result = self.agent.invoke({"messages": [{"role": "user", "content": user_prompt}]})
            message_text = extract_final_message_text(result)
            response_text = message_text.strip()
        except Exception:
            logger.exception(
                "Execution stage failed | flow_run_id=%s | component=%s | elapsed=%.2fs",
                flow_run_id,
                self.component_name,
                time.perf_counter() - started_at,
            )
            raise

        logger.debug(
            "Execution stage completed | flow_run_id=%s | component=%s | elapsed=%.2fs",
            flow_run_id,
            self.component_name,
            time.perf_counter() - started_at,
        )

        if not response_text:
            response_text = "The agent did not provide a response."

        return {
            "user_friendly_response": response_text,
        }
