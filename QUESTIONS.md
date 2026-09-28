# Questions for reviewers

Answer any. One line is fine. "I don't know, but here's how I'd find out" is a good answer. The numbers are stable, so a comment can cite "Q7" and still make sense later.

H- and A-numbers refer to `HYPOTHESES.md`.

## Authority and grants

1. **Where does authority live?** H1 checks grants copied onto each chunk. A1 treats those as a hint and re-derives access live from the relational store that owns grants. Which would you run, and what did the other one cost you? Is a hint copy of grants in the index acceptable if it never decides anything?

2. **Derived knowledge.** H7 says a summary is visible only to people who could see every source. With any-of grants, set intersection is too strict: sources `{sales, production}` and `{sales, finance}` intersect to `{sales}`, but someone holding `{production, finance}` could see both sources and is locked out. The exact version is a list of grant sets, all of which must be satisfied. Is the extra complexity worth it, or is "too strict" the right default?

3. **Derived knowledge over time.** When a source's grants tighten or it is deleted, every derivative has to be rebuilt or withdrawn. How would you track that dependency at scale, and is it acceptable for a derivative to be stale for a bounded time?

4. **Grant expressiveness.** Scope-id grants are cheap to filter on but coarse. When a single document needs to be visible to one person, what would you do: mint a scope for it, add a small per-chunk person list, or something else? What breaks first as tenants grow?

5. **Capability profiles.** A3 assigns people named profiles that govern both tool permissions and readable scopes. Does tying "may know" to "may do" help reviewers, or does it couple two things that change at different rates?

6. **Policy engines.** Would you express grants in a policy language (Cedar, OpenFGA, SpiceDB) instead of plain scope sets, given the pre-filter has to be cheap? If yes, how do you turn the policy into an index filter without expanding it to every object id?

## Retrieval

7. **Hybrid inside the engine or beside it.** Is sparse plus dense with fusion inside one vector engine good enough for identifiers like `AW-2410-DG`, or does exact-id lookup belong in a separate keyword path (Postgres, or a plain identifier index) that runs first?

8. **Tokenisation of identifiers.** The baseline keeps `J-24817` as one token. Users will also type `24817`, `j24817` and `J 24817`. Where should that normalisation live, and how do you keep it from matching the look-alike `J-24871`?

9. **Abstention.** BM25 returns something for almost every query, including both of the fixture queries whose right answer is nothing. How would you decide "nothing relevant" for dense, sparse and fused scores, given fused scores are not calibrated? Should abstention be the retriever's job, the ranker's, or the answering model's?

10. **Demotion.** H6 demotes by whole rank positions. On the fixtures that pushes an AI-derived summary out of the top five on q10. Is a fixed position penalty right, should it depend on shortlist length, or is there a better scheme that stays independent of score scale?

## Storage and operations

11. **Tenant layout.** One collection with a tenant index, tiered multitenancy, or a collection per tenant? Expect tens of tenants, each small, a few with large document stores.

12. **One store or two.** A11 puts a small curated corpus in Postgres with pgvector, beside its grants, and bulk material in a dedicated vector engine. Is the transactional benefit worth two stores and a merge step?

13. **Re-embedding.** Tenants may bring their own embedding provider. What does that do to collection layout, and to switching models later? Are index generations (H14) worth their storage cost?

14. **Cache invalidation.** Per-tenant `policy_version` (A10) or per-principal? Where have you seen grant-driven cache invalidation go wrong?

15. **Audit.** Should the query text be in the retrieval audit log, hashed, or dropped? Should a failed audit write fail the query?

## Evaluation

16. **Evaluation.** What would you add to `eval.py` before trusting it to choose between retrievers? How large does the gold set need to be, and do general RAG evaluation frameworks (RAGAS, TruLens, DeepEval) help when the most important failure is a leak rather than a bad answer?

17. **What is missing from `PRIOR_ART.md`?** Especially anything you have used in production.
