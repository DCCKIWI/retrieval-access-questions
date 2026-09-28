# Experiment: vector vs keyword vs hybrid, under grants

## Question

On a corpus that mixes plain-language writing with exact business identifiers, where does vector-only retrieval fail, where does keyword-only fail, and how much does hybrid recover? All of it with grants enforced, because a result the person should not see counts as a failure whatever its relevance.

## What exists

- `fixtures/`: 18 chunks across two fictional tenants, 4 principals, 17 queries with gold answers. Traps included: look-alike job numbers (J-24817, J-24871, J-24187), look-alike SKUs, a superseded procedure, a draft with no grants, a derived summary built from three sources, the same job number in another tenant, a query whose answer is permitted but whose explanation is withheld (q09), and two queries whose correct answer is nothing (q11, q17).
- `eval.py`: loads the fixtures, runs a retriever, reports recall@5, MRR, ordering checks and leaks. A leak fails the run. `visible()` and `demote()` are the shared rules every retriever uses.
- `check_rules.py`: plain-assert checks of `visible()` and `demote()` against the edge cases in `HYPOTHESES.md` (H2, H3, H6).
- A BM25 baseline, pure Python. Current output: exact-id recall@5 1.00 and MRR 1.00; semantic recall@5 0.81 and MRR 0.79; mixed 1.00 and 1.00; 6 irrelevant results on the two should-be-empty queries; no leaks. The semantic recall drop on q10 comes from rank-based demotion pushing the AI-derived, assumed-confidence summary from 5th to 6th; see `QUESTIONS.md` Q10.

## The work

1. **Vector retriever.** Any engine with filtered search: Qdrant in local mode (`QdrantClient(":memory:")` or a local container), or Postgres with pgvector. One dense embedding model of your choice. Grants as an indexed field created before ingest, tenant as a partitioning key. Pre-filter in the query, then re-check with `visible()` from `eval.py` before returning.
2. **Hybrid retriever.** Dense plus sparse (BM25 or SPLADE-style), fused (RRF or DBSF). Either inside one engine or as two paths merged; say which and why.
3. **Grow the gold set** to at least 50 queries. Keep the balance roughly a third exact-id, a third semantic, a third mixed, plus a handful of should-be-empty. Add at least five traps of your own. The current 17 are too easy for BM25 to lose much.
4. **Abstention.** Propose a way for each retriever to return nothing when nothing is relevant (q11, q17), and show its effect on the numbers.
5. **Write-up**, one page: the table from `eval.py` for all three retrievers, where each one failed and why, and what you would change in `HYPOTHESES.md` or `contract/retrieval_store.py` after doing this.

## Rules

- No leaks. A leak is a failed submission, not a lower score.
- Use `demote()` from `eval.py` or propose a better one; keep H6's principle (relevance first, demotion inside the shortlist, independent of score scale).
- No keys on disk. If the embedding model needs a key, read it from your own environment at runtime and say so. A local model (for example via FastEmbed) is preferred.
- Record model names and versions, engine version, and the exact commands to reproduce.
- Only use dependencies with a licence that permits commercial use. List them.

## Size

A day to two days of work. If it is going to take longer, stop and say why. That is useful information too.
