# NOTE

- This document is provided as a **starter template only**.
- Customers must review, update, and validate this content to ensure it meets their **functional, security, compliance, and operational requirements** before deployment.

# Ak Country Reference Blueprint

A LangChain + FastAPI workflow built to interpret natural-language requests for the
Snowflake `ak_country` table, emit safe SQL, execute it through a Snowflake tool, and
return concise user-friendly answers without ever persisting outputs to disk.

## Overview

- **Workflow**: Three sequential agents handle query interpretation, SQL construction, and execution/response generation.
- **Primary goal**: Let users ask country and geographic reference questions in plain English, rely on the generated
  `DisCountryAgenticTool` for metadata and read-only SQL execution, and return a natural language response that
  clearly states the answer or why the request cannot be satisfied.
- **Persistence**: Workflow outputs are **never written** to files. `execution.save_output` is `false`, and `/ask`
  responses carry the final answer directly in JSON.

## Workflow Stages

| Stage | Description | Inputs | Outputs | Tools |
| --- | --- | --- | --- | --- |
| `metadata_and_query_understanding_agent` | Interprets the user query to identify requested fields and validated filters, and uses `DisCountryAgenticTool` to verify the `ak_country` columns. | `user_natural_language_query`, `current_year` (knowledge_context is currently supplied as an empty placeholder) | `requested_fields`, `validated_filters`, `query_support_status`, `latest_ak_country_metadata` | `DisCountryAgenticTool` |
| `sql_generation_and_validation_agent` | Generates safe, read-only SELECT SQL limited to `ak_country` or surfaces an unsupported flag when the request cannot be satisfied. | Prior stage outputs plus metadata | `validated_sql_query`, `unsupported_query_flag` | None |
| `query_execution_and_response_agent` | Executes the validated query (when supported) and summarizes results; otherwise returns a clear unsupported response. | `validated_sql_query`, `unsupported_query_flag`, `latest_ak_country_metadata`, `knowledge_context` | `user_friendly_response` | `DisCountryAgenticTool` |

Each stage exposes dedicated OpenAI `gpt-4.1` primary models with `gpt-4.1-mini` fallbacks and is traced when LangSmith is enabled.

## API

### `GET /health`

Returns:

```json
{"status": "ok"}
```

### `POST /ask`

Executes the new three-stage workflow.

#### Request

```json
{
  "user_natural_language_query": "List countries in the Caribbean with numeric codes"
}
```

#### Response

```json
{
  "user_natural_language_query": "List countries in the Caribbean with numeric codes",
  "validated_sql_query": "SELECT country_name, numeric_code FROM ak_country WHERE region = 'Caribbean';",
  "unsupported_query_flag": false,
  "user_friendly_response": "Caribbean countries with numeric codes: ..."
}
```

- The API accepts only `user_natural_language_query`; `knowledge_context` is currently an empty placeholder passed internally.
- `current_year` is supplied automatically.
- Final answers are returned directly; no files are written.

## Tooling

This project now relies on the language-model-aware `DisCountryAgenticTool` generated from the `rdbms-snowflake` skill. It provides metadata discovery and read-only execution for the Snowflake `ak_country` table, ensuring every stage reads only authorized columns.

<!-- BEGIN GENERATED TOOL: rdbms-snowflake:DISCOUNTRYAGENTICTOOL -->
## Snowflake RDBMS Tool Configuration: `DisCountryAgenticTool`

This generated tool uses tool-specific Snowflake configuration with the prefix `DISCOUNTRYAGENTICTOOL`.

The generated tool applies non-secret values from `supported_tools[].configuration` directly
as generated defaults. Runtime environment variables with the prefix `DISCOUNTRYAGENTICTOOL` override
those non-secret defaults when provided. The PAT secret reference is always supplied only by
`DISCOUNTRYAGENTICTOOL_PAT_SECRET`.

Generated default keys present: `account, database, host, schema, user, warehouse`.

Generated SQL execution is unrestricted by this tool. SQL is sent to Snowflake as provided,
and Snowflake permissions determine what succeeds.

```env
DISCOUNTRYAGENTICTOOL_ACCOUNT=
DISCOUNTRYAGENTICTOOL_USER=
DISCOUNTRYAGENTICTOOL_PAT_SECRET=
DISCOUNTRYAGENTICTOOL_WAREHOUSE=
DISCOUNTRYAGENTICTOOL_DATABASE=
DISCOUNTRYAGENTICTOOL_SCHEMA=
DISCOUNTRYAGENTICTOOL_HOST=
```

`DISCOUNTRYAGENTICTOOL_PAT_SECRET` is required at runtime and must contain the SecretsManager secret
name for this tool's Snowflake PAT. This value is intentionally not read from
`supported_tools[].configuration`. Do not store PAT secret names, PAT values, passwords,
tokens, private keys, or connection strings in source code or payloads.

The generated tool can discover authorized Snowflake metadata at runtime when called without
a query. Use metadata scopes such as `databases`, `schemas`, `tables`, and `columns` to
inspect allowed objects, then call the tool again with the required SQL query.

Static table schema is not required in the supported tool payload. The generated tool relies
on Snowflake metadata visible to the configured user.
<!-- END GENERATED TOOL: rdbms-snowflake:DISCOUNTRYAGENTICTOOL -->

## Environment Variables

- `OPENAI_API_KEY_SECRET`, `ANTHROPICAI_API_KEY_SECRET`, `GEMINIAI_API_KEY_SECRET`, `BEDROCK_AI_API_KEY_SECRET` – secret names for provider credentials.
- `CLOUD_PROVIDER`, `AWS_REGION`, `AZURE_KEY_VAULT_URL` – configure secret retrieval.
- `TRACING_BACKEND=LANGSMITH` – enables LangSmith tracing; pair with `LANGSMITH_API_KEY_SECRET` or `LANGCHAIN_API_KEY_SECRET` and optionally `LANGSMITH_PROJECT`/`LANGSMITH_ENDPOINT`.
- `DISCOUNTRYAGENTICTOOL_*` – overrides for the generated Snowflake tool, with `DISCOUNTRYAGENTICTOOL_PAT_SECRET` pointing to the PAT secret name.
- `LOG_LEVEL`, `API_HOST`, `PORT`, `API_ROOT_PATH`, `CONTEXT` – standard runtime controls.

## Setup & Execution

```bash
uv sync
PYTHONPATH=src uv run python -m latest_ai_development.main
```

`FastAPI` exposes `/health` and `/ask`, while the CLI entrypoint `run()` remains available for local testing.
