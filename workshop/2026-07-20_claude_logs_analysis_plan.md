# Analysis Plan: claude_logs

## Connection
pipeline: claude_logs
dataset: claude_logs (dev_mode — resolved at runtime via `pipeline.dataset()`)
destination: duckdb

## Profile Summary
Data window: 2026-06-20 → 2026-07-20 (one month). 919 log records, 14 sessions, 5 projects, 1 real model (`claude-opus-4-8`, plus 1 `<synthetic>` record).

| table | rows | key columns | notes |
|-------|------|-------------|-------|
| sessions | 919 | type, timestamp, session_id, cwd, git_branch, message__model, message__usage__* | root table; `timestamp` temporal; token usage lives here on `assistant` rows |
| sessions__message__content | 565 | type, name, input__* | content blocks; `type='tool_use'` rows carry tool `name` |

Notable facts from profiling:
- Record `type` mix: assistant 371, user 179, attachment 103, last-prompt 72, ai-title 57, queue-operation 44, file-history-snapshot 34, mode 19, permission-mode 18, system 17, file-history-delta 5.
- Token totals: cache_read **16.08M**, cache_creation 2.73M, output 389K, input 362K — prompt caching dominates consumption.
- Top tools: Bash 66, Read 26, NotebookEdit 20, ToolSearch 11, WebFetch 6, Write 5.
- cwd/session paths carry no PII beyond the local username in the path; no email/phone/ssn columns present.

## Questions
1. [x] How has activity (assistant vs user turns) changed over time? → Chart 1
2. [x] How does token consumption break down over time? → Chart 2
3. [x] Which tools does Claude Code use most? → Chart 3
4. [x] Which projects get the most activity? → Chart 4
5. [x] What is the overall token composition (cache vs I/O)? → Chart 5
6. [x] What kinds of log records make up a session? → Chart 6
7. [x] Which sessions were the most intense? → Chart 7

## Data Gaps
(none — cost in dollars is not in the data; only token counts are available)

## Chart 1: Daily Activity — Assistant vs User Turns
question: How has activity changed over time?
type: line
x: day (daily)
y: count of turns, split by role
source: sessions

```sql
SELECT CAST(timestamp AS DATE) AS day, 'assistant' AS kind, COUNT(*) AS turns
FROM sessions WHERE type = 'assistant' AND timestamp IS NOT NULL GROUP BY 1
UNION ALL
SELECT CAST(timestamp AS DATE) AS day, 'user', COUNT(*)
FROM sessions WHERE type = 'user' AND timestamp IS NOT NULL GROUP BY 1
ORDER BY day, kind
```

```altair
alt.Chart(df).mark_line(point=True).encode(
    x=alt.X("day:T", title="Day"),
    y=alt.Y("turns:Q", title="Turns"),
    color=alt.Color("kind:N", title="Role"),
    tooltip=["day:T", "kind:N", "turns:Q"],
).properties(title="Daily Activity — Assistant vs User Turns")
```

## Chart 2: Token Usage Over Time by Type
question: How does token consumption break down over time?
type: stacked area
x: day (daily)
y: sum of tokens, split by token type
source: sessions

```sql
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
```

```altair
alt.Chart(df).mark_area().encode(
    x=alt.X("day:T", title="Day"),
    y=alt.Y("tokens:Q", title="Tokens", stack=True),
    color=alt.Color("token_type:N", title="Token type"),
    tooltip=["day:T", "token_type:N", "tokens:Q"],
).properties(title="Token Usage Over Time by Type")
```

## Chart 3: Tool Usage Frequency
question: Which tools does Claude Code use most?
type: bar (horizontal)
x: calls
y: tool
source: sessions__message__content

```sql
SELECT
  CASE WHEN starts_with(name, 'mcp__') THEN 'MCP · ' || split_part(name, '__', 3) ELSE name END AS tool,
  COUNT(*) AS calls
FROM sessions__message__content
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
source: sessions

```sql
SELECT
  regexp_replace(cwd, '^.*/zoom-camp/', '') AS project,
  COUNT(*) FILTER (WHERE type = 'assistant') AS assistant_turns,
  COUNT(DISTINCT session_id) AS sessions
FROM sessions WHERE cwd IS NOT NULL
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
question: What is the overall token composition (cache vs I/O)?
type: bar
x: token_type
y: total tokens
source: sessions

```sql
SELECT 'input' AS token_type, SUM(COALESCE(message__usage__input_tokens,0)) AS tokens FROM sessions
UNION ALL
SELECT 'output', SUM(COALESCE(message__usage__output_tokens,0)) FROM sessions
UNION ALL
SELECT 'cache_read', SUM(COALESCE(message__usage__cache_read_input_tokens,0)) FROM sessions
UNION ALL
SELECT 'cache_creation', SUM(COALESCE(message__usage__cache_creation_input_tokens,0)) FROM sessions
ORDER BY tokens DESC
```

```altair
alt.Chart(df).mark_bar().encode(
    x=alt.X("token_type:N", sort="-y", title="Token type"),
    y=alt.Y("tokens:Q", title="Total tokens"),
    tooltip=["token_type:N", "tokens:Q"],
).properties(title="Total Token Composition (cache vs I/O)")
```

## Chart 6: Log Record Type Distribution
question: What kinds of log records make up a session?
type: bar (horizontal)
x: n
y: record_type
source: sessions

```sql
SELECT type AS record_type, COUNT(*) AS n
FROM sessions GROUP BY 1 ORDER BY n DESC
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
source: sessions

```sql
SELECT substr(session_id, 1, 8) AS session, MIN(CAST(timestamp AS DATE)) AS day,
  COUNT(*) FILTER (WHERE type = 'assistant') AS assistant_turns,
  SUM(COALESCE(message__usage__output_tokens,0)) AS output_tokens
FROM sessions WHERE session_id IS NOT NULL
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
