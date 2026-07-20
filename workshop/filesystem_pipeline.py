"""dlt filesystem pipeline: load local Claude Code session logs (raw JSONL) into DuckDB.

Reads Claude Code session transcripts from ~/.claude/projects/<encoded-repo>/<session>.jsonl,
one JSON object per line, and loads them fully normalized into DuckDB. Each transcript line
becomes a row in the `sessions` root table; nested payloads (message, toolUseResult,
attachment, ...) are expanded by dlt into linked child tables.

bucket_url is read from .dlt/config.toml under [sources.filesystem].
file_glob is set inline so the pattern lives next to the code that depends on it.
"""

import dlt
from dlt.sources.filesystem import filesystem, read_jsonl

# Encoded project folders for this repo (the llm-zoomcamp-2026-code repo and its
# workshop subfolder). fsspec `*` matches within a single path segment, so this
# matches `...-2026-code/` and `...-2026-code-workshop/` but not the capstone repo.
FILE_GLOB = "-Users-jordan-Developer-zoom-camp-llm-zoomcamp-2026-code*/*.jsonl"


def load_sessions() -> None:
    """Load Claude session-log records from the configured bucket into DuckDB."""
    pipeline = dlt.pipeline(
        pipeline_name="claude_logs",
        destination="duckdb",
        dataset_name="claude_logs",
        dev_mode=True,  # fresh dataset on every run during dev
    )

    reader = (filesystem(file_glob=FILE_GLOB) | read_jsonl()).with_name("sessions")

    # These two fields are dicts keyed by *dynamic* values — file paths and
    # question text — so dlt's default normalization mints a new set of columns
    # for every distinct key, growing the `sessions` table without bound (and
    # emitting "columns received no data" warnings for the sparse leftovers).
    # Store each as a single JSON value so the key becomes data, not schema.
    reader.apply_hints(
        columns={
            "snapshot__tracked_file_backups": {"data_type": "json"},
            "tool_use_result__answers": {"data_type": "json"},
        }
    )

    load_info = pipeline.run(reader, write_disposition="replace")
    print(load_info)
    print(pipeline.last_trace.last_normalize_info)


if __name__ == "__main__":
    load_sessions()
