# Analysis Plan: agent_traces

## Connection
pipeline: agent_traces
dataset: agent_traces_logs (resolved at runtime via `pipeline.dataset()`)
destination: duckdb

## Profile Summary
Data window: 2026-01-01 00:00 → 2026-01-02 14:53 UTC (~38 hours). 20,000 log records loaded from the REST `/logs` endpoint (of 1,000,000 available), 2,476 sessions, 5 projects, 1 version (`2.1.198`).

| table | rows | key columns | notes |
|-------|------|-------------|-------|
| logs | 20000 | type, timestamp, session_id, cwd, git_branch, usage__input_tokens, usage__output_tokens, message__role, message__model | root table; `timestamp` temporal; token usage lives here (top-level `usage`) on `assistant` rows |
| logs__message__content | 19668 | type, name, text | message content blocks; `type='tool_use'` rows carry tool `name` |

Notable facts from profiling:
- Record `type` mix: assistant 13,024, user 6,976 (only two types in this API, unlike the filesystem source's 11).
- Token totals: input **330.1M**, output **26.2M** — no cache-token fields are exposed by this API (unlike the filesystem `claude_logs` source).
- Top tools (evenly distributed synthetic data): Read 895, Grep 837, WebFetch 835, Edit 833, Task 832, Bash 826, Write 810, Glob 776.
- 5 projects under `/home/dev/projects/*`; no PII columns present (synthetic demo data).

## Differences vs the `claude_logs` (filesystem) report
- Root table `logs` (not `sessions`); child table `logs__message__content` (not `sessions__message__content`).
- Tokens at `usage__input_tokens` / `usage__output_tokens` (not `message__usage__*`); no cache-token series.
- Time series bucketed **hourly** (data spans ~38h) rather than daily.
- Project path prefix is `/home/dev/projects/` (not `.../zoom-camp/`).

## Questions
1. [x] How has activity (assistant vs user turns) changed over time? → Chart 1
2. [x] How does token consumption break down over time? → Chart 2
3. [x] Which tools does Claude Code use most? → Chart 3
4. [x] Which projects get the most activity? → Chart 4
5. [x] What is the overall token composition (input vs output)? → Chart 5
6. [x] What kinds of log records make up the data? → Chart 6
7. [x] Which sessions were the most intense? → Chart 7

## Data Gaps
- No cache-token fields on this API (only input/output token counts).
- No cost-in-dollars field; only token counts are available.

## Chart 1: Hourly Activity — Assistant vs User Turns
question: How has activity changed over time?
type: line
x: hour (hourly)
y: count of turns, split by role
source: logs

```sql
SELECT date_trunc('hour', timestamp) AS hour, type AS kind, COUNT(*) AS turns
FROM logs WHERE type IN ('assistant','user') AND timestamp IS NOT NULL
GROUP BY 1, 2 ORDER BY 1, 2
```

```altair
alt.Chart(df).mark_line(point=True).encode(
    x=alt.X("hour:T", title="Hour"),
    y=alt.Y("turns:Q", title="Turns"),
    color=alt.Color("kind:N", title="Role"),
    tooltip=["hour:T", "kind:N", "turns:Q"],
).properties(title="Hourly Activity — Assistant vs User Turns")
```

## Chart 2: Token Usage Over Time by Type
question: How does token consumption break down over time?
type: stacked area
x: hour (hourly)
y: sum of tokens, split by token type
source: logs

```sql
SELECT date_trunc('hour', timestamp) AS hour, 'input' AS token_type, SUM(COALESCE(usage__input_tokens,0)) AS tokens
FROM logs WHERE timestamp IS NOT NULL GROUP BY 1
UNION ALL
SELECT date_trunc('hour', timestamp) AS hour, 'output', SUM(COALESCE(usage__output_tokens,0))
FROM logs WHERE timestamp IS NOT NULL GROUP BY 1
ORDER BY hour, token_type
```

```altair
alt.Chart(df).mark_area().encode(
    x=alt.X("hour:T", title="Hour"),
    y=alt.Y("tokens:Q", title="Tokens", stack=True),
    color=alt.Color("token_type:N", title="Token type"),
    tooltip=["hour:T", "token_type:N", "tokens:Q"],
).properties(title="Token Usage Over Time by Type")
```

## Chart 3: Tool Usage Frequency
question: Which tools does Claude Code use most?
type: bar (horizontal)
x: calls
y: tool
source: logs__message__content

```sql
SELECT
  CASE WHEN starts_with(name, 'mcp__') THEN 'MCP · ' || split_part(name, '__', 3) ELSE name END AS tool,
  COUNT(*) AS calls
FROM logs__message__content
WHERE type = 'tool_use' AND name IS NOT NULL
GROUP BY 1
ORDER BY calls DESC
```

```altair
alt.Chart(df).mark_bar().encode(
    x=alt.X("calls:Q", title="Calls"),
    y=alt.Y("tool:N", sort="-x", title="Tool"),
    tooltip=["tool:N", "calls:Q"],
).properties(title="Tool Usage Frequency")
```

## Chart 4: Activity by Project
question: Which projects get the most activity?
type: bar (horizontal)
x: assistant_turns
y: project
source: logs

```sql
SELECT
  regexp_replace(cwd, '^.*/projects/', '') AS project,
  COUNT(*) FILTER (WHERE type = 'assistant') AS assistant_turns,
  COUNT(DISTINCT session_id) AS sessions
FROM logs WHERE cwd IS NOT NULL
GROUP BY 1 ORDER BY assistant_turns DESC
```

```altair
alt.Chart(df).mark_bar().encode(
    x=alt.X("assistant_turns:Q", title="Assistant turns"),
    y=alt.Y("project:N", sort="-x", title="Project (cwd)"),
    tooltip=["project:N", "assistant_turns:Q", "sessions:Q"],
).properties(title="Activity by Project")
```

## Chart 5: Total Token Composition
question: What is the overall token composition (input vs output)?
type: bar
x: token_type
y: total tokens
source: logs

```sql
SELECT 'input' AS token_type, SUM(COALESCE(usage__input_tokens,0)) AS tokens FROM logs
UNION ALL
SELECT 'output', SUM(COALESCE(usage__output_tokens,0)) FROM logs
ORDER BY tokens DESC
```

```altair
alt.Chart(df).mark_bar().encode(
    x=alt.X("token_type:N", sort="-y", title="Token type"),
    y=alt.Y("tokens:Q", title="Total tokens"),
    tooltip=["token_type:N", "tokens:Q"],
).properties(title="Total Token Composition (input vs output)")
```

## Chart 6: Log Record Type Distribution
question: What kinds of log records make up the data?
type: bar (horizontal)
x: n
y: record_type
source: logs

```sql
SELECT type AS record_type, COUNT(*) AS n
FROM logs GROUP BY 1 ORDER BY n DESC
```

```altair
alt.Chart(df).mark_bar().encode(
    x=alt.X("n:Q", title="Records"),
    y=alt.Y("record_type:N", sort="-x", title="Record type"),
    tooltip=["record_type:N", "n:Q"],
).properties(title="Log Record Type Distribution")
```

## Chart 7: Session Intensity — Top Sessions by Turns
question: Which sessions were the most intense?
type: bar (horizontal)
x: assistant_turns
y: session (short id)
source: logs

```sql
SELECT substr(session_id, 1, 8) AS session, MIN(CAST(timestamp AS DATE)) AS day,
  COUNT(*) FILTER (WHERE type = 'assistant') AS assistant_turns,
  SUM(COALESCE(usage__output_tokens,0)) AS output_tokens
FROM logs WHERE session_id IS NOT NULL
GROUP BY session_id ORDER BY assistant_turns DESC LIMIT 15
```

```altair
alt.Chart(df).mark_bar().encode(
    x=alt.X("assistant_turns:Q", title="Assistant turns"),
    y=alt.Y("session:N", sort="-x", title="Session (short id)"),
    color=alt.Color("output_tokens:Q", title="Output tokens", scale=alt.Scale(scheme="blues")),
    tooltip=["session:N", "day:T", "assistant_turns:Q", "output_tokens:Q"],
).properties(title="Session Intensity — Top Sessions by Turns")
```
