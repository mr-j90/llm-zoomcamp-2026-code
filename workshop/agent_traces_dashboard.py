import marimo

__generated_with = "0.23.13"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import altair as alt
    import dlt

    return alt, dlt, mo


@app.cell
def _(dlt):
    pipeline = dlt.attach("agent_traces")
    dataset = pipeline.dataset()
    return (dataset,)


@app.cell
def _(mo):
    mo.md(r"""
    # Claude Code Agent-Traces Report

    Loaded from the `agent_traces` dlt pipeline (REST `/logs` endpoint → DuckDB).

    **Window:** 2026-01-01 → 2026-01-02 (~38h) · **20,000** log records (of 1M available) · **2,476** sessions · **5** projects · version **2.1.198**.
    """)
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Activity over time
    """)
    return


@app.cell
def _(dataset):
    df_chart1 = dataset("""
        SELECT date_trunc('hour', timestamp) AS hour, type AS kind, COUNT(*) AS turns
        FROM logs WHERE type IN ('assistant','user') AND timestamp IS NOT NULL
        GROUP BY 1, 2 ORDER BY 1, 2
    """).df()
    return (df_chart1,)


@app.cell
def _(alt, df_chart1):
    _chart = alt.Chart(df_chart1).mark_line(point=True).encode(
        x=alt.X("hour:T", title="Hour"),
        y=alt.Y("turns:Q", title="Turns"),
        color=alt.Color("kind:N", title="Role"),
        tooltip=["hour:T", "kind:N", "turns:Q"],
    ).properties(title="Hourly Activity — Assistant vs User Turns")
    _chart
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Token usage
    """)
    return


@app.cell
def _(dataset):
    df_chart2 = dataset("""
        SELECT date_trunc('hour', timestamp) AS hour, 'input' AS token_type, SUM(COALESCE(usage__input_tokens,0)) AS tokens
        FROM logs WHERE timestamp IS NOT NULL GROUP BY 1
        UNION ALL
        SELECT date_trunc('hour', timestamp) AS hour, 'output', SUM(COALESCE(usage__output_tokens,0))
        FROM logs WHERE timestamp IS NOT NULL GROUP BY 1
        ORDER BY hour, token_type
    """).df()
    return (df_chart2,)


@app.cell
def _(alt, df_chart2):
    _chart = alt.Chart(df_chart2).mark_area().encode(
        x=alt.X("hour:T", title="Hour"),
        y=alt.Y("tokens:Q", title="Tokens", stack=True),
        color=alt.Color("token_type:N", title="Token type"),
        tooltip=["hour:T", "token_type:N", "tokens:Q"],
    ).properties(title="Token Usage Over Time by Type")
    _chart
    return


@app.cell
def _(dataset):
    df_chart5 = dataset("""
        SELECT 'input' AS token_type, SUM(COALESCE(usage__input_tokens,0)) AS tokens FROM logs
        UNION ALL
        SELECT 'output', SUM(COALESCE(usage__output_tokens,0)) FROM logs
        ORDER BY tokens DESC
    """).df()
    return (df_chart5,)


@app.cell
def _(alt, df_chart5):
    _chart = alt.Chart(df_chart5).mark_bar().encode(
        x=alt.X("token_type:N", sort="-y", title="Token type"),
        y=alt.Y("tokens:Q", title="Total tokens"),
        tooltip=["token_type:N", "tokens:Q"],
    ).properties(title="Total Token Composition (input vs output)")
    _chart
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Tools & projects
    """)
    return


@app.cell
def _(dataset):
    df_chart3 = dataset("""
        SELECT
          CASE WHEN starts_with(name, 'mcp__') THEN 'MCP · ' || split_part(name, '__', 3) ELSE name END AS tool,
          COUNT(*) AS calls
        FROM logs__message__content
        WHERE type = 'tool_use' AND name IS NOT NULL
        GROUP BY 1
        ORDER BY calls DESC
    """).df()
    return (df_chart3,)


@app.cell
def _(alt, df_chart3):
    _chart = alt.Chart(df_chart3).mark_bar().encode(
        x=alt.X("calls:Q", title="Calls"),
        y=alt.Y("tool:N", sort="-x", title="Tool"),
        tooltip=["tool:N", "calls:Q"],
    ).properties(title="Tool Usage Frequency")
    _chart
    return


@app.cell
def _(dataset):
    df_chart4 = dataset("""
        SELECT
          regexp_replace(cwd, '^.*/projects/', '') AS project,
          COUNT(*) FILTER (WHERE type = 'assistant') AS assistant_turns,
          COUNT(DISTINCT session_id) AS sessions
        FROM logs WHERE cwd IS NOT NULL
        GROUP BY 1 ORDER BY assistant_turns DESC
    """).df()
    return (df_chart4,)


@app.cell
def _(alt, df_chart4):
    _chart = alt.Chart(df_chart4).mark_bar().encode(
        x=alt.X("assistant_turns:Q", title="Assistant turns"),
        y=alt.Y("project:N", sort="-x", title="Project (cwd)"),
        tooltip=["project:N", "assistant_turns:Q", "sessions:Q"],
    ).properties(title="Activity by Project")
    _chart
    return


@app.cell
def _(mo):
    mo.md(r"""
    ## Sessions & record composition
    """)
    return


@app.cell
def _(dataset):
    df_chart7 = dataset("""
        SELECT substr(session_id, 1, 8) AS session, MIN(CAST(timestamp AS DATE)) AS day,
          COUNT(*) FILTER (WHERE type = 'assistant') AS assistant_turns,
          SUM(COALESCE(usage__output_tokens,0)) AS output_tokens
        FROM logs WHERE session_id IS NOT NULL
        GROUP BY session_id ORDER BY assistant_turns DESC LIMIT 15
    """).df()
    return (df_chart7,)


@app.cell
def _(alt, df_chart7):
    _chart = alt.Chart(df_chart7).mark_bar().encode(
        x=alt.X("assistant_turns:Q", title="Assistant turns"),
        y=alt.Y("session:N", sort="-x", title="Session (short id)"),
        color=alt.Color("output_tokens:Q", title="Output tokens", scale=alt.Scale(scheme="blues")),
        tooltip=["session:N", "day:T", "assistant_turns:Q", "output_tokens:Q"],
    ).properties(title="Session Intensity — Top Sessions by Turns")
    _chart
    return


@app.cell
def _(dataset):
    df_chart6 = dataset("""
        SELECT type AS record_type, COUNT(*) AS n
        FROM logs GROUP BY 1 ORDER BY n DESC
    """).df()
    return (df_chart6,)


@app.cell
def _(alt, df_chart6):
    _chart = alt.Chart(df_chart6).mark_bar().encode(
        x=alt.X("n:Q", title="Records"),
        y=alt.Y("record_type:N", sort="-x", title="Record type"),
        tooltip=["record_type:N", "n:Q"],
    ).properties(title="Log Record Type Distribution")
    _chart
    return


if __name__ == "__main__":
    app.run()
