from __future__ import annotations

import logging
import time
from typing import Any

from latest_ai_development.chains.sql_generation_and_validation_agent_chain_builder import (
    build_sql_generation_and_validation_agent_chain,
)
from latest_ai_development.config.settings import get_stages_config
from latest_ai_development.stages.base_stage import BaseStage

logger = logging.getLogger(__name__)


class SQLGenerationAndValidationAgentStage(BaseStage):
    component_name = "sql_generation_and_validation_agent"

    def __init__(self) -> None:
        self.chain = build_sql_generation_and_validation_agent_chain()
        self.stage_cfg = get_stages_config()[self.component_name]

    def invoke(self, inputs: dict[str, Any]) -> dict[str, Any]:
        required_keys = [
            "requested_fields",
            "validated_filters",
            "query_support_status",
            "latest_ak_country_metadata",
        ]
        missing = [key for key in required_keys if key not in inputs]
        if missing:
            raise ValueError(f"Missing required inputs for {self.component_name}: {', '.join(missing)}")

        flow_run_id = str(inputs.get("flow_run_id") or "unknown").strip() or "unknown"
        logger.debug(
            "SQL generation stage started | flow_run_id=%s | component=%s",
            flow_run_id,
            self.component_name,
        )

        started_at = time.perf_counter()
        try:
            result = self.chain.invoke(
                {
                    "requested_fields": inputs.get("requested_fields"),
                    "validated_filters": inputs.get("validated_filters"),
                    "query_support_status": inputs.get("query_support_status"),
                    "latest_ak_country_metadata": inputs.get("latest_ak_country_metadata"),
                    "current_year": inputs.get("current_year", ""),
                    "knowledge_context": inputs.get("knowledge_context", ""),
                }
            )
        except Exception:
            logger.exception(
                "SQL generation stage failed | flow_run_id=%s | component=%s | elapsed=%.2fs",
                flow_run_id,
                self.component_name,
                time.perf_counter() - started_at,
            )
            raise

        validated_sql = (getattr(result, "validated_sql_query", None) or "").strip()
        unsupported_flag = bool(getattr(result, "unsupported_query_flag", False))

        logger.debug(
            "SQL generation stage completed | flow_run_id=%s | component=%s | supported=%s | elapsed=%.2fs",
            flow_run_id,
            self.component_name,
            not unsupported_flag,
            time.perf_counter() - started_at,
        )

        return {
            "validated_sql_query": validated_sql,
            "unsupported_query_flag": unsupported_flag,
        }
