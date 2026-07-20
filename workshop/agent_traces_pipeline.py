"""dlt REST API pipeline: load Claude Code "agent traces" logs into DuckDB.

Reads the `/logs` endpoint of the public test agent-traces API and loads the
records fully normalized into DuckDB. Each log entry becomes a row in the `logs`
root table; the nested `message` and `usage` objects are expanded by dlt into
columns (`usage__input_tokens`, `usage__output_tokens`, `message__role`, ...),
and the `message.content` block array (text / tool_use) is expanded into the
`logs__message__content` child table.

The endpoint uses offset-based pagination (`offset`/`limit`, max 1000 rows per
request) and reports `total` / `next_offset`. We cap the load with the offset
paginator's `maximum_offset` so a run pulls exactly `max_records` rows.

base_url is read from .dlt/config.toml under [sources.agent_traces]. The API is
public — no credentials required.
"""

import dlt
from dlt.sources.rest_api import RESTAPIConfig, rest_api_resources

PAGE_SIZE = 1000  # API maximum rows per request


@dlt.source(name="agent_traces")
def agent_traces_source(
    base_url: str = dlt.config.value,
    max_records: int = 20_000,
    page_size: int = PAGE_SIZE,
):
    """Load Claude Code agent-trace logs from the /logs endpoint.

    Args:
        base_url: API base URL. Auto-loaded from [sources.agent_traces] in config.toml.
        max_records: Total rows to load. Enforced via the offset paginator's
            maximum_offset, so exactly this many rows are pulled (default 20,000).
        page_size: Rows per request (API max 1000).

    Example:
        pipeline.run(agent_traces_source())                 # 20k rows
        pipeline.run(agent_traces_source(max_records=2000)) # smoke test
    """
    config: RESTAPIConfig = {
        "client": {
            "base_url": base_url,
            "paginator": {
                "type": "offset",
                "limit": page_size,
                "offset": 0,
                "offset_param": "offset",
                "limit_param": "limit",
                "total_path": "total",
                "maximum_offset": max_records,
            },
        },
        "resources": [
            {
                "name": "logs",
                "primary_key": "uuid",
                "write_disposition": "replace",
                "endpoint": {
                    "path": "logs",
                    "data_selector": "logs",
                },
            },
        ],
    }
    yield from rest_api_resources(config)


def load_agent_traces(max_records: int = 20_000) -> None:
    """Load `max_records` agent-trace logs from the REST API into DuckDB."""
    pipeline = dlt.pipeline(
        pipeline_name="agent_traces",
        destination="duckdb",
        dataset_name="agent_traces_logs",  # distinct from pipeline name (avoids DuckDB catalog/schema clash)
    )

    load_info = pipeline.run(agent_traces_source(max_records=max_records))
    print(load_info)
    print(pipeline.last_trace.last_normalize_info)


if __name__ == "__main__":
    load_agent_traces()
