from __future__ import annotations

import json
import logging
import time
from typing import Any

from latest_ai_development.agents.metadata_and_query_understanding_agent_builder import (
    build_metadata_and_query_understanding_agent,
    extract_final_message_text,
)
from latest_ai_development.config.settings import get_stages_config
from latest_ai_development.prompts.prompt_builder import (
    build_metadata_and_query_understanding_user_prompt,
)
from latest_ai_development.stages.base_stage import BaseStage

logger = logging.getLogger(__name__)


class MetadataAndQueryUnderstandingAgentStage(BaseStage):
    component_name = "metadata_and_query_understanding_agent"

    def __init__(self) -> None:
        self.agent = build_metadata_and_query_understanding_agent()
        self.stage_cfg = get_stages_config()["metadata_and_query_understanding_agent"]

    def invoke(self, inputs: dict[str, Any]) -> dict[str, Any]:
        flow_run_id = str(inputs.get("flow_run_id") or "unknown").strip() or "unknown"
        query = str(inputs.get("user_natural_language_query") or "").strip()

        if not query:
            logger.error(
                "Metadata stage validation failed | flow_run_id=%s | component=%s | missing=user_natural_language_query",
                flow_run_id,
                self.component_name,
            )
            raise ValueError("Missing required input: user_natural_language_query")

        logger.debug(
            "Metadata stage started | flow_run_id=%s | component=%s | query=%s",
            flow_run_id,
            self.component_name,
            query,
        )

        started_at = time.perf_counter()
        try:
            user_prompt = build_metadata_and_query_understanding_user_prompt(self.stage_cfg, inputs)
            result = self.agent.invoke({"messages": [{"role": "user", "content": user_prompt}]})
            message_text = extract_final_message_text(result)
            outputs = self._parse_agent_output(message_text)
        except Exception:
            logger.exception(
                "Metadata stage execution failed | flow_run_id=%s | component=%s | elapsed=%.2fs",
                flow_run_id,
                self.component_name,
                time.perf_counter() - started_at,
            )
            raise

        logger.debug(
            "Metadata stage completed | flow_run_id=%s | component=%s | requested_fields=%s | filters=%s | supported=%s | elapsed=%.2fs",
            flow_run_id,
            self.component_name,
            outputs.get("requested_fields"),
            outputs.get("validated_filters"),
            outputs.get("query_support_status"),
            time.perf_counter() - started_at,
        )

        return outputs

    def _parse_agent_output(self, text: str) -> dict[str, Any]:
        payload = self._extract_json_payload(text)

        requested_fields = self._ensure_string_list(payload.get("requested_fields"))
        validated_filters = self._ensure_string_list(payload.get("validated_filters"))
        query_support_status = str(payload.get("query_support_status") or "unsupported").strip()
        metadata_summary = str(payload.get("latest_ak_country_metadata") or "").strip()

        return {
            "requested_fields": requested_fields,
            "validated_filters": validated_filters,
            "query_support_status": query_support_status or "unsupported",
            "latest_ak_country_metadata": metadata_summary,
        }

    def _extract_json_payload(self, text: str) -> dict[str, Any]:
        trimmed = text.strip()
        if not trimmed:
            return {}

        start = trimmed.find("{")
        end = trimmed.rfind("}")
        if start == -1 or end == -1 or end < start:
            return {}

        candidate = trimmed[start : end + 1]
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            logger.warning("Metadata stage returned invalid JSON | component=%s | snippet=%s", self.component_name, candidate)
            return {}

    def _ensure_string_list(self, value: Any) -> list[str]:
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        if isinstance(value, str):
            trimmed = value.strip()
            return [trimmed] if trimmed else []
        return []
