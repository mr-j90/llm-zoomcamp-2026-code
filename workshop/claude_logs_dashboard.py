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
    pipeline = dlt.attach("claude_logs")
    dataset = pipeline.dataset()
    return (dataset,)


@app.cell
def _(mo):
    mo.md(r"""
    # Claude Code Usage Report

    Loaded from the `claude_logs` dlt pipeline (Claude Code session transcripts → DuckDB).

    **Window:** 2026-06-20 → 2026-07-20 · **919** log records · **14** sessions · **5** projects · model **claude-opus-4-8**.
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
        SELECT CAST(timestamp AS DATE) AS day, 'assistant' AS kind, COUNT(*) AS turns
        FROM sessions WHERE type = 'assistant' AND timestamp IS NOT NULL GROUP BY 1
        UNION ALL
        SELECT CAST(timestamp AS DATE) AS day, 'user', COUNT(*)
        FROM sessions WHERE type = 'user' AND timestamp IS NOT NULL GROUP BY 1
        ORDER BY day, kind
    """).df()
    return (df_chart1,)


@app.cell
def _(alt, df_chart1):
    _chart = alt.Chart(df_chart1).mark_line(point=True).encode(
        x=alt.X("day:T", title="Day"),
        y=alt.Y("turns:Q", title="Turns"),
        color=alt.Color("kind:N", title="Role"),
        tooltip=["day:T", "kind:N", "turns:Q"],
    ).properties(title="Daily Activity — Assistant vs User Turns")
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
        SELECT CAST(timestamp AS DATE) AS day, 'input' AS token_type, SUM(COALESCE(message__usage__input_tokens,0)) AS tokens
        FROM sessions WHERE timestamp IS NOT NULL GROUP BY 1
        UNION ALL
        SELECT CAST(timestamp AS DATE) AS day, 'output', SUM(COALESCE(message__usage__output_tokens,0))
        FROM sessions WHERE timestamp IS NOT NULL GROUP BY 1
        UNION ALL
        SELECT CAST(timestamp AS DATE) AS day, 'cache_read', SUM(COALESCE(message__usage__cache_read_input_tokens,0))
        FROM sessions WHERE timestamp IS NOT NULL GROUP BY 1
        UNION ALL
        SELECT CAST(timestamp AS DATE) AS day, 'cache_creation', SUM(COALESCE(message__usage__cache_creation_input_tokens,0))
        FROM sessions WHERE timestamp IS NOT NULL GROUP BY 1
        ORDER BY day, token_type
    """).df()
    return (df_chart2,)


@app.cell
def _(alt, df_chart2):
    _chart = alt.Chart(df_chart2).mark_area().encode(
        x=alt.X("day:T", title="Day"),
        y=alt.Y("tokens:Q", title="Tokens", stack=True),
        color=alt.Color("token_type:N", title="Token type"),
        tooltip=["day:T", "token_type:N", "tokens:Q"],
    ).properties(title="Token Usage Over Time by Type")
    _chart
    return


@app.cell
def _(dataset):
    df_chart5 = dataset("""
        SELECT 'input' AS token_type, SUM(COALESCE(message__usage__input_tokens,0)) AS tokens FROM sessions
        UNION ALL
        SELECT 'output', SUM(COALESCE(message__usage__output_tokens,0)) FROM sessions
        UNION ALL
        SELECT 'cache_read', SUM(COALESCE(message__usage__cache_read_input_tokens,0)) FROM sessions
        UNION ALL
        SELECT 'cache_creation', SUM(COALESCE(message__usage__cache_creation_input_tokens,0)) FROM sessions
        ORDER BY tokens DESC
    """).df()
    return (df_chart5,)


@app.cell
def _(alt, df_chart5):
    _chart = alt.Chart(df_chart5).mark_bar().encode(
        x=alt.X("token_type:N", sort="-y", title="Token type"),
        y=alt.Y("tokens:Q", title="Total tokens"),
        tooltip=["token_type:N", "tokens:Q"],
    ).properties(title="Total Token Composition (cache vs I/O)")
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
        FROM sessions__message__content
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
          regexp_replace(cwd, '^.*/zoom-camp/', '') AS project,
          COUNT(*) FILTER (WHERE type = 'assistant') AS assistant_turns,
          COUNT(DISTINCT session_id) AS sessions
        FROM sessions WHERE cwd IS NOT NULL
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
          SUM(COALESCE(message__usage__output_tokens,0)) AS output_tokens
        FROM sessions WHERE session_id IS NOT NULL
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
        FROM sessions GROUP BY 1 ORDER BY n DESC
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
