from __future__ import annotations

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from latest_ai_development.config.settings import get_stages_config
from latest_ai_development.llm.llm_factory import get_llm_candidates
from latest_ai_development.llm.model_attempt_logging import (
    get_model_attempts,
    with_model_attempt_logging,
)
from latest_ai_development.prompts.prompt_builder import build_sql_generation_and_validation_prompt


class SQLGenerationAndValidationOutput(BaseModel):
    validated_sql_query: str | None
    unsupported_query_flag: bool


def build_sql_generation_and_validation_agent_chain():
    stages_cfg = get_stages_config()
    stage_cfg = stages_cfg.get("sql_generation_and_validation_agent")

    if not stage_cfg:
        raise ValueError("Missing 'sql_generation_and_validation_agent' configuration in stages.yaml")

    model_config = stage_cfg.get("model")
    parser = PydanticOutputParser(pydantic_object=SQLGenerationAndValidationOutput)
    prompt = build_sql_generation_and_validation_prompt(
        stage_cfg,
        parser.get_format_instructions(),
    )

    primary_attempt, fallback_attempts = get_model_attempts("sql_generation_and_validation_agent", model_config)
    attempts = [primary_attempt, *fallback_attempts]

    chains = [
        prompt
        | with_model_attempt_logging(llm, attempts[index], retry=index > 0)
        | parser
        for index, llm in enumerate(get_llm_candidates(model_config))
    ]

    if not chains:
        raise ValueError("No LLMS configured for sql_generation_and_validation_agent")

    if len(chains) == 1:
        return chains[0]

    return chains[0].with_fallbacks(chains[1:])
