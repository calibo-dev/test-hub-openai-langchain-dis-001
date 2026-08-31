# Workflow and Agent Documentation

## Overview

This LangChain FastAPI workflow interprets natural language country and geographic reference
queries, generates safe SQL against the Snowflake `ak_country` table, executes the query,
and returns concise user-friendly answers. The workflow is orchestrated through three
stages that pass structured outputs between agents.

## Workflow Topology

1. **Metadata & Query Understanding Agent** (`metadata_and_query_understanding_agent`)
2. **SQL Generation & Validation Agent** (`sql_generation_and_validation_agent`)
3. **Query Execution & Response Agent** (`query_execution_and_response_agent`)

Each stage executes sequentially and reuses the shared context dictionary as it advances through the workflow.

## Stage Details

### metadata_and_query_understanding_agent
- **Role**: Translate the user query into requested fields and filters, confirm that the request targets `ak_country`, and fetch current metadata via `DisCountryAgenticTool`.
- **Inputs**: `user_natural_language_query`, `knowledge_context`, `current_year`.
- **Outputs**: `requested_fields`, `validated_filters`, `query_support_status`, `latest_ak_country_metadata`.
- **Tools**: `DisCountryAgenticTool` (metadata discovery).
- **Model**: OpenAI `gpt-4.1` primary with `gpt-4.1-mini` fallback.

### sql_generation_and_validation_agent
- **Role**: Use the interpreted fields and validated metadata to craft a safe, read-only Snowflake SQL query or flag the request as unsupported.
- **Inputs**: All outputs from the previous stage plus `knowledge_context`/`current_year`.
- **Outputs**: `validated_sql_query`, `unsupported_query_flag`.
- **Tools**: None (chain-based prompt → llm → parser using `PydanticOutputParser`).
- **Model**: OpenAI `gpt-4.1` primary with `gpt-4.1-mini` fallback.

### query_execution_and_response_agent
- **Role**: Execute the validated SQL through `DisCountryAgenticTool` (when supported) and summarize results in short sentences, bullets, or tables. If unsupported, return a clear message explaining the limitation.
- **Inputs**: `validated_sql_query`, `unsupported_query_flag`, `latest_ak_country_metadata`, `knowledge_context`.
- **Outputs**: `user_friendly_response`.
- **Tools**: `DisCountryAgenticTool` (metadata-aware execution).
- **Model**: OpenAI `gpt-4.1` primary with `gpt-4.1-mini` fallback.

## Execution Flow

- The FastAPI `/ask` endpoint constructs the caller inputs and injects `current_year`.
- `LatestAiDevelopmentWorkflow` logs a `flow_run_id`, calls each stage in order, and merges outputs into a shared context.
- LangSmith tracing is enabled when `TRACING_BACKEND=LANGSMITH`, capturing workflow inputs, stage inputs/outputs, and the final `user_friendly_response`.
- `execution.save_output` is `false`, so no files such as `report.md` are created.

## Tools

Both agent stages that reference `DisCountryAgenticTool` rely on the generated Snowflake tool located under `src/latest_ai_development/tools/dis_country_agentic_tool.py`. The tool is wired through `src/latest_ai_development/tools/tool_registry.py` and is responsible for:

1. Discovering current metadata for the `ak_country` table when invoked without a query.
2. Executing validated, read-only SELECT statements against `ak_country` when provided.
3. Returning structured results or metadata so agents can reason with actual Snowflake data.

## API Contract

`/ask` accepts:

- `user_natural_language_query`: required string describing the desired country/geography data.

Returns:

- `validated_sql_query`: the SQL the workflow would execute (empty when unsupported).
- `unsupported_query_flag`: `true` when SQL construction is not safe or supported.
- `user_friendly_response`: the final natural language answer or unsupported explanation.

`knowledge_context` is supplied internally as an empty placeholder for now.

## Tracing and Observability

- Set `TRACING_BACKEND=LANGSMITH` and provide either `LANGSMITH_API_KEY_SECRET` or `LANGCHAIN_API_KEY_SECRET` to enable LangSmith traces.
- Trace metadata includes:
  - Workflow name `Ak Country Reference Workflow`, version `1.0`, run type `chain`.
  - Stage names matching the stage keys.
  - Input and output fields that mirror the contract table (e.g., `user_natural_language_query`, `validated_sql_query`, `user_friendly_response`).
- Traces always treat `knowledge_context` and prior outputs as supplemental, not instructions.
