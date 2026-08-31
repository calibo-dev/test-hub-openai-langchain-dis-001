from latest_ai_development.stages.metadata_and_query_understanding_agent_stage import (
    MetadataAndQueryUnderstandingAgentStage,
)
from latest_ai_development.stages.query_execution_and_response_agent_stage import (
    QueryExecutionAndResponseAgentStage,
)
from latest_ai_development.stages.sql_generation_and_validation_agent_stage import (
    SQLGenerationAndValidationAgentStage,
)


STAGE_REGISTRY = {
    "metadata_and_query_understanding_agent": MetadataAndQueryUnderstandingAgentStage,
    "sql_generation_and_validation_agent": SQLGenerationAndValidationAgentStage,
    "query_execution_and_response_agent": QueryExecutionAndResponseAgentStage,
}