# Working hypotheses

The sketch in this repo is built on the rules below. None of them is settled. Each is written so it can become a test, and each is here to be argued with.

Where there is a credible alternative, it sits directly under the hypothesis as **A**-numbered text, with its trade stated. Neither is presented as the answer. If you have run either in production, that is the comment most worth leaving.

## Access

**H1. Recall is not authority.** A retrieval engine deciding that a chunk is relevant says nothing about whether this person may see it. Access is checked on the way out, every time, even when the query was already filtered.

> **A1. Recall proposes, the system of record authorises.** The index holds nothing that decides access. It may carry grants as a hint so it can pre-filter, but for every candidate it returns, access is re-derived live from the relational store that owns grants (Postgres, say). A grant change takes effect on the next query with no re-index, and a stale or corrupted index cannot widen access. The cost is a lookup per result set, and two sources of grant data that can drift (the hint and the truth), where drift only ever costs recall. `Authoriser` in `contract/retrieval_store.py` is the shape of it.

**H2. Fail closed.** A chunk with missing, empty or malformed grants is invisible to everyone. There is no default grant. Malformed includes a grant list that is not a list, a non-string entry, or a scope id with any whitespace in it: `"scope:sales "` is not `"scope:sales"`, and nothing is trimmed or case-folded. The visibility check answers "not visible" for all of these rather than raising, so a bad row cannot become a crash that a caller retries around. A retrieval error returns nothing, not "everything we got before the error".

**H3. Exact scope-id grants.** A chunk carries a small set of scope ids (`scope:sales`, `scope:production`). A principal holds a small set of scope ids. Visible means the two sets intersect. No prefix matching and no inheritance down a scope tree. The reasoning: with prefixes, the effective grant depends on the spelling of ids that nobody reviews as permissions. `scope:sales-archive` quietly falls under `scope:sales`, and renaming a scope becomes a permission change.

> **A3. Capability-profile grants.** People are not given scope ids directly. They are assigned named capability profiles ("estimator", "installer"), each a reviewed bundle that says both which tools the person may call and which scopes they may read. Scope ids stay exact; the profile is the unit of assignment and review. The cost is one more indirection. The payoff is that what a person may know and what they may do come from one object, reviewed once.

**H4. Two kinds of principal only.** A tenant (the paying business) and a person. Teams, channels and chat rooms are delivery addresses and hold no grants of their own. One login can belong to several tenants.

**H5. Tenant isolation is physical first, logical second.** Every query carries a mandatory tenant filter. Where the risk justifies it, separation is enforced by storage (separate collection, shard or database role), because a `WHERE` clause on its own is not a boundary.

## Ranking

**H6. Relevance first, confidence second.** Results are ranked by relevance. Confidence (verified, documented, reported, assumed) and provenance (approved, draft, superseded, AI-derived) only demote within the shortlist, and demotion is counted in whole rank positions, never by multiplying scores. Scores from BM25, cosine similarity and rank fusion sit on different scales with different gaps, so a multiplicative weight demotes by a different amount depending on which retriever produced the score. A superseded procedure can still appear. It just should not beat the current one.

**H7. Derived knowledge inherits the most restrictive grant.** A summary built from three chunks is visible only to principals who could see every source, and every source is listed in `derived_from`. When a source's grants tighten or the source is deleted, its derivatives are rebuilt or withdrawn. How to express the combined grant exactly is open: see question 2.

## Content

**H8. Index meaning, not values.** The index holds what things are and what people wrote about them: procedures, job notes, quotes, transcripts, field definitions. Live values (stock on hand, prices, balances, statuses) come from the system of record at answer time through a governed tool call, never from the index. Identifiers such as job numbers and SKUs are indexed so a chunk can be found and then linked to its live record.

**H9. No long-lived secrets on disk.** No `.env` files with keys on any deployed host. Local development uses the developer's own identity or throwaway dev-only credentials. Tenants may bring their own model or embedding keys; those live in a secrets vault, not in config.

## Operations

**H10. Cache keys include both `content_version` and `policy_version`.** A grant change must invalidate cached answers even when no content changed.

> **A10. One `policy_version` per tenant.** Any grant or profile change anywhere in a tenant bumps a single counter, and every cached answer for that tenant goes stale. It is coarse, and at small tenant sizes that costs little, but it is easy to get right: nobody has to work out which principals a group or profile edit affected. A per-principal version is finer and is where invalidation bugs hide.

**H11. One seam.** Applications call a `RetrievalStore` interface (`contract/retrieval_store.py`), never a vendor client directly. The sketch assumes Qdrant; pgvector is a live alternative. Swapping or adding an engine should not touch callers.

> **A11. Split the corpus by kind.** A small curated corpus (reviewed procedures, definitions, the facts people rely on) lives in Postgres with pgvector, in the same database and transaction as the grants that govern it. Bulk material (transcripts, document archives) lives in a dedicated engine such as Qdrant. The cost is two stores and a merge step at query time. The payoff is that the material that most needs to be right is governed transactionally, and the bulk store can be rebuilt from source without ceremony.

**H12. Every retrieval is audited.** Who asked, which tenant, which policy version, which scopes were applied, the outcome, and which chunk ids came back. Ids only: the audit log must not become a second copy of the content. Whether the query text is stored, hashed or dropped is open, as is whether a failed audit write fails the query.

**H13. Outcomes are distinguishable.** A caller can tell "results", "nothing relevant" and "error" apart. "Nothing relevant" never distinguishes "nothing exists" from "something exists that you may not see": saying so would leak the existence of withheld material.

**H14 (option). Index generations.** Re-embedding or re-chunking builds a new generation beside the live one; switching is one pointer change per tenant, and the generation id is part of the cache key and the audit record. Offered for comment; the alternative is re-embedding in place and accepting a mixed index during the rebuild.
