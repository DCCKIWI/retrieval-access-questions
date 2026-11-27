# Prior art

Scan date: 28 September 2026, updated 29 September; Semantica added 27 November. Anything in this space moves monthly, so re-check versions before relying on a line.

Evidence grades:
- **Primary**: the project's own docs, release notes, licence file or repo.
- **Secondary**: a third-party write-up, benchmark or mirror.
- **To verify**: recalled or inferred, not yet checked against a source. Corrections to these are especially welcome.

## 1. Retrieval engines

| Project | What matters here | Licence | Grade |
|---|---|---|---|
| Qdrant | Payload indexes make filtered search run inside the HNSW graph instead of filtering afterwards. Indexes should exist before ingest; adding one later means rebuilding HNSW to get the filter-aware edges. Keyword index with `is_tenant` for tenant partitioning. 1.16 (Nov 2025) added tiered multitenancy (small tenants share a collection, large ones are promoted to their own shard) and ACORN for multiple weakly selective filters. Sparse vectors plus the Query API give hybrid in one engine. Server-side BM25 sparse vectors arrived in 1.15.2 (release v1.15.2, PR #6891). | Apache-2.0 | Primary |
| pgvector | Filtering used to happen after the HNSW scan, so a filter matching 10% of rows returned about 4 of 40 candidates. 0.8.0 (Nov 2024) added iterative index scans that keep scanning until enough rows pass the filter. They are off by default and capped by `hnsw.max_scan_tuples` (default 20,000). Lives in the same database, and the same transaction, as relational grant data. | PostgreSQL | Primary |
| ParadeDB pg_search | BM25 inside Postgres, built on Tantivy, pairs with pgvector for hybrid. Avoids a second store for keyword search. | AGPL-3.0 | Primary |
| Meilisearch | Full-text, semantic and hybrid in one engine, strong typo tolerance (useful for customer names typed badly). Tenant tokens are signed keys with an embedded search filter, so a filter can travel with the caller instead of being trusted from the request. | Community Edition MIT. Enterprise Edition (sharding) under BSL 1.1 or commercial, not for production without an agreement. | Primary |
| Weaviate | Native multi-tenancy: one shard per tenant inside a collection, with tenants that can be set active, inactive or offloaded to cold storage. Hybrid BM25 plus vector search built in. | BSD-3-Clause | To verify |
| Elasticsearch / OpenSearch | Mature BM25, dense vectors and hybrid, plus document- and field-level security. The licence split matters: Elasticsearch moved from Apache-2.0 to SSPL / Elastic License 2.0 in 2021 and added AGPL-3.0 as an option in 2024; OpenSearch is the Apache-2.0 fork, now under the Linux Foundation. Document-level security is a paid tier in Elasticsearch and included in the OpenSearch security plugin. | See text | To verify |
| pg_trgm; keyword fields with edge n-grams | Two standard ways to find identifiers: trigram similarity in Postgres (catches typos and near-misses, but also scores look-alikes such as `J-24817` and `J-24871` as close), and an Elasticsearch/OpenSearch `keyword` field plus an edge n-gram analyser for prefix matching on ids. Either can run as an exact-id path in front of semantic search. | pg_trgm: PostgreSQL | To verify |

Notes:
- The three things the hypotheses need from an engine are pre-filtering on scope ids inside the index, tenant partitioning, and hybrid search. Qdrant, Weaviate, OpenSearch and pgvector with a BM25 extension each offer all three in different shapes. The `hybrid_vs_vector` experiment is set up to test the hybrid claim on the fixture data.
- A commonly repeated statement is that "pgvector HNSW applies WHERE after the scan". That was true before 0.8. It is now true only when iterative scans are off or the cap is hit. `experiments/grant_starvation.py` shows why the cap still matters for narrow principals.
- Meilisearch's tenant-token idea is a useful pattern whatever the engine: the permitted filter is minted server-side and signed, never assembled from what the client sent.
- pg_search's AGPL, Meilisearch Enterprise's BSL, and Elasticsearch's SSPL/ELv2 options each need a legal view before use in a hosted multi-tenant service.

## 2. Permission-aware retrieval

| Project | What matters here | Licence | Grade |
|---|---|---|---|
| SpiceDB and `langchain-spicedb` | Supports both patterns: post-filter (retrieve, then check each hit) and pre-filter (call LookupResources for every resource the user can see, then run a filtered vector search). Authzed and Docker blog posts say OpenAI uses SpiceDB behind ChatGPT connectors, citing figures of roughly 37 billion documents and 5 million connector users. | Apache-2.0 (both) | Primary for code and licences; Secondary for the OpenAI claim and figures |
| OpenFGA | Same shape as SpiceDB. The standard `ListObjects` call is capped (1,000 results by default) and returns partial results when it hits its deadline, which makes pre-filtering by an expanded object list unreliable at size. `StreamedListObjects` avoids the cap. | Apache-2.0 | Primary |
| warden (github.com/geminimir/warden) | States the problem cleanly: post-filtering collapses recall when a principal is authorised on 1% of the corpus, and pre-filtering by an expanded id list costs time and space proportional to everything they can see. More than a sketch: a pluggable `AuthzBackend`, a Postgres engine and an OpenFGA adapter. Fail-closed, with an audit trail. | To verify | Primary (repo) |
| Onyx (formerly Danswer) | Open-source enterprise search and chat with 40+ connectors, hybrid search, and document permissions mirrored from the source apps. Community Edition is MIT; per-user permission sync from sources appears to sit in the paid edition. An end-user product rather than a library. | CE MIT, EE commercial | Primary for licence, Secondary on which features are EE |
| Cedar | A policy language and evaluator with formal analysis. Partial evaluation can reduce a policy to a residual condition, which is one route from a rich policy to an index filter. | Apache-2.0 | To verify |
| Amazon Bedrock Knowledge Bases with Verified Permissions | Metadata filters on retrieval, with Verified Permissions (Cedar) as the policy decision point. A reference for a managed "retrieve, then authorise" split. | Commercial service | To verify |
| Azure AI Search security trimming | The documented pattern stores group or user ids in a string collection field and filters with `search.in`. Newer preview features carry source permissions (for example from Entra-backed stores) into the index. | Commercial service | To verify |
| Vertex AI Search | Access control for connected data sources, with results trimmed to what the signed-in identity can see in the source. | Commercial service | To verify |
| Permissive-default RBAC samples | At least one public "RAG with RBAC" sample defaults to allow when a document has no ACL. A missing ACL then means "everyone", which is the failure H2 is written against. | n/a | Observed; left unattributed |

Notes:
- Exact scope-id grants sidestep the cost problem warden describes. A chunk carries a few scope ids and a person holds a few, so the pre-filter is a short list no matter how many chunks the person can see. The trade is expressiveness: "only one named person can see this one document" needs a scope minted for it. See `QUESTIONS.md` Q4 and Q6.
- Onyx is a useful reference for how source-system permissions get pulled in by connectors (SharePoint, Drive, Confluence), licence permitting.

## 3. Parsing and chunking

| Project | What matters here | Licence | Grade |
|---|---|---|---|
| Docling | Parses PDF, DOCX, PPTX, XLSX, HTML, images and audio into one document model, keeps table structure and reading order, runs locally. Ships as a library, an HTTP service (docling-serve) and an MCP server. Hosted by LF AI & Data. | Code MIT; the models it uses have their own licences | Primary |
| Independent parser benchmark (applied-artificial-intelligence/pdf-parser-benchmark) | Across 353 documents, parser ranking changed sharply by document type. Invoices were hard for every parser tested (best around 50%). Docling ranked lower on plain-text accuracy but was among the best at keeping structure. | n/a | Secondary |

Notes:
- A locally run parser such as Docling keeps documents inside the operator's boundary; its model licences need checking one by one.
- Under H8 there is little reason to parse ERP documents such as invoices and delivery dockets for their numbers: the values come from the system of record. Indexing what the document is about and linking it to the record is enough.

## 4. Whole RAG platforms

| Project | Why look at it | Licence | Grade |
|---|---|---|---|
| RAGFlow | Deep document understanding and citation-grounded answers. Very active (v0.26.0 in June 2026). | Apache-2.0 | Secondary |
| R2R (SciPhi) | Hybrid search, knowledge graphs, user and document management behind a REST API. Closest in shape to "RAG as a service". | MIT | Primary |
| LlamaIndex Qdrant hybrid integration | Shows the knobs that matter in practice: separate top-k for the sparse and dense legs, then fusion. | MIT | Primary for features; licence To verify |
| Semantica | A Python knowledge-graph and "context graph" library: about 40 ingestors, entity and relation extraction, conflict detection between sources, decision records, and W3C PROV-O provenance export. Its access control is a per-namespace permission dictionary held in memory that search does not consult, and its bundled API is protected by one shared key, so results are not trimmed per person. Its unreleased grounded-context assembler withdraws registered summaries and citations when the evidence behind them is retracted: close to gap 4 for derived content, but not for grants. The email ingestor (IMAP or POP3 with a password) keeps recipients as metadata, not as who may read the message. Version 0.8.0; first release November 2025. | MIT | Primary (repo read at `084a6d4`, 26 Nov 2026); the assembler from its changelog and reference docs, not its code |

These all bring their own user model, permission model and storage. Adopting any of them wholesale means running a second governance system beside the one that owns grants. They are worth reading for ingestion pipelines, chunking and citation formats.

## 5. Evaluation

| Project | What matters here | Licence | Grade |
|---|---|---|---|
| RAGAS | Context precision and recall, faithfulness and answer relevance, mostly LLM-judged. | Apache-2.0 | To verify |
| TruLens | Feedback functions and tracing for RAG pipelines. | MIT | To verify |
| DeepEval | Pytest-style test cases with RAG metrics. | Apache-2.0 | To verify |

None of these scores authorisation. A leak check (was anything returned that this principal may not see?) still has to be written against the grant model, as `eval.py` does.

## 6. Market reference

| Product | Why it matters | Grade |
|---|---|---|
| Glean | Commercial enterprise search and assistant; mirrors each source system's permissions through its connectors and trims results per user. | To verify |
| Microsoft 365 Copilot | Grounds answers through Microsoft Graph and honours existing SharePoint and Entra permissions. The widely discussed side effect is oversharing: it faithfully exposes whatever the existing permissions already allow. | To verify |

Both show the "mirror the source permissions" model at scale, and its main weakness: the retrieval layer is only as tight as the permissions it inherits.

## 7. Gaps the prior art leaves open

Nothing above, alone or combined, obviously covers these. They are written as requirements that look unsolved or under-served; if you know a project that does handle one, that is exactly the comment wanted.

1. One policy for what a person may know and what they may do, shared between retrieval and tool permissions.
2. Fail-closed by default, including on errors, partial results and malformed grant data.
3. Relevance-first ranking with provenance and confidence demotion inside the shortlist, independent of the retriever's score scale.
4. Derived-knowledge grants: summaries inherit the most restrictive grant of their sources, and are rebuilt or withdrawn when a source tightens.
5. A policy version in the cache key, so a grant change invalidates answers even when content has not changed.
6. Tenant-brought embedding and model keys, with no secrets on disk.

Is there an existing project that covers these? What would you build on?
