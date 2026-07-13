# Takeaway — Search Evaluation Metrics

> Module 04 (Evaluation), Lesson 05 · [source](https://github.com/DataTalksClub/llm-zoomcamp/blob/main/04-evaluation/lessons/05-search-metrics.md)

## The one-liner

Once you have ground-truth query→relevant-doc pairs, you score your retriever with two
metrics: **Hit Rate** (did the right doc show up at all?) and **MRR** (how high did it
rank?). Both consume the same input: a list of per-query relevance lists.

## Input shape

Run each query through search, take the top-k results, and mark each position `1` if it's
the relevant doc, `0` otherwise. One list per query:

```python
relevance = [
    [0, 0, 1, 0, 0],   # relevant doc found at position 3
    [1, 0, 0, 0, 0],   # found at position 1 (best)
    [0, 0, 0, 0, 0],   # miss — not in top-k
    ...
]
```

Ground truth here assumes **one relevant doc per query** — that assumption matters for how
you read the numbers (see caveats).

## Hit Rate (a.k.a. Recall@k)

**What:** fraction of queries where the relevant doc appears *anywhere* in the top-k.
Position doesn't matter — presence does.

**Formula:** `HR = (# queries with ≥1 hit) / (total queries)`

```python
def hit_rate(relevance):
    cnt = 0
    for line in relevance:
        if 1 in line:
            cnt = cnt + 1
    return cnt / len(relevance)
```

**Worked example:** 14 hits / 15 queries = **0.933**

## Mean Reciprocal Rank (MRR)

**What:** rewards ranking the relevant doc *high*. Each query scores `1 / rank` of the
first hit; miss = 0. Then average over all queries.

- position 1 → 1.0
- position 2 → 0.5
- position 3 → 0.333
- not found → 0

**Formula:** `MRR = mean( 1 / rank_of_first_relevant_doc )`

```python
def mrr(relevance):
    total_score = 0.0
    for line in relevance:
        for rank in range(len(line)):
            if line[rank] == 1:
                total_score = total_score + 1 / (rank + 1)
                break
    return total_score / len(relevance)
```

**Worked example:** total 12.333 / 15 queries = **0.822**

## How they relate

- **Hit Rate is the upper bound for MRR.** If a query is a hit at position 1, it
  contributes 1.0 to both. Any hit below position 1 contributes less to MRR — so
  `MRR ≤ Hit Rate`, always.
- The **gap between them tells you about ranking quality.** Same Hit Rate but lower MRR =
  right docs are being found but buried too deep.
- Rule of thumb: **Hit Rate** answers "can we find it?"; **MRR** answers "do we surface it
  first?"

## Interpretation caveats

- **Treat >95% with suspicion.** Especially with synthetic/LLM-generated ground truth,
  sky-high scores usually mean the questions leaked the answer, not that retrieval is great.
- **One-relevant-doc assumption undersells reality.** A "miss" may still have returned a
  genuinely useful doc that just wasn't the labeled one — the metric can't see that.
- **There's no universal "good" threshold.** Acceptable values depend on the use case; use
  these to *compare* configurations (boosts, embeddings, k), not as absolute grades.

## Tie-in to this repo

These are the metrics to run against `04-Eveluation/data/ground_truth-new.csv`. The RAG
search under evaluation is `RAGWithUsage.search()` in `04-Eveluation/evaluation_utils.py`
(boosts: question 1.0, answer 2.0, section 0.1; k=5) — tuning those boosts is exactly the
kind of change Hit Rate / MRR are meant to score.
