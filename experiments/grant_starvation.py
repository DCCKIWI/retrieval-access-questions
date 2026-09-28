"""Grant starvation: why filtering after retrieval fails.

A person who can see a small slice of the corpus asks a question. Three strategies:

  post-filter   take the global top-K by similarity, then drop what they can't see
  deepen+cap    keep scanning the global ranking until k permitted hits or a cap
                (the shape of pgvector's iterative scans, hnsw.max_scan_tuples)
  pre-filter    restrict the search to permitted chunks first (for example a
                payload or WHERE filter on grant scope ids)

Exact brute-force search stands in for the vector index, so these numbers are the
best case. A real approximate index makes post-filter worse, not better.

The pre-filter column is not measured. Under exact search, restricting to permitted
chunks returns the true permitted top-k by construction, so it is 1.00 by definition.
A real filtered ANN index (HNSW with filter-aware traversal, iterative scans, ACORN)
will score below that, and by how much is what an engine benchmark has to show.

Numpy only. No network. Run:  python experiments/grant_starvation.py
"""
import numpy as np

RNG = np.random.default_rng(20260928)
N_CHUNKS = 20_000
DIM = 64
N_SCOPES = 200
N_QUERIES = 200
K = 10               # results the caller wants
POST_FILTER_TOP = 50 # global candidates fetched before filtering
DEEPEN_BATCH = 50
DEEPEN_CAP = 2_000   # max candidates examined before giving up


def unit(x):
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


def main():
    vectors = unit(RNG.normal(size=(N_CHUNKS, DIM)).astype(np.float32))
    chunk_scope = RNG.integers(0, N_SCOPES, size=N_CHUNKS)   # one scope id per chunk
    anchors = RNG.integers(0, N_CHUNKS, size=N_QUERIES)
    queries = unit(vectors[anchors] + 0.8 * RNG.normal(size=(N_QUERIES, DIM)).astype(np.float32))
    order = np.argsort(-(queries @ vectors.T), axis=1)       # global ranking per query

    print(f"{N_CHUNKS:,} chunks, {N_SCOPES} scopes, {N_QUERIES} queries, want top {K}\n")
    header = (f"{'scopes held':>11} {'visible':>8} {'visible chunks':>15} | "
              f"{'post-filter':>18} | {'deepen+cap':>26} | {'pre-filter':>10}")
    print(header)
    print(f"{'':>11} {'':>8} {'':>15} | {'recall  short-rate':>18} | "
          f"{'recall  short-rate  scanned':>26} | {'recall*':>10}")
    print("-" * len(header))

    for held in (100, 20, 4, 1):
        scopes = RNG.choice(N_SCOPES, size=held, replace=False)
        permitted = np.isin(chunk_scope, scopes)

        post_recall, post_short = [], 0
        deep_recall, deep_short, deep_scanned = [], 0, []
        for q in range(N_QUERIES):
            ranked = order[q]
            truth = set(ranked[permitted[ranked]][:K])

            post = [i for i in ranked[:POST_FILTER_TOP] if permitted[i]][:K]
            post_recall.append(len(truth & set(post)) / K)
            post_short += len(post) < K

            got, scanned = [], 0
            while len(got) < K and scanned < DEEPEN_CAP:
                batch = ranked[scanned:scanned + DEEPEN_BATCH]
                got += [i for i in batch if permitted[i]]
                scanned += DEEPEN_BATCH
            got = got[:K]
            deep_recall.append(len(truth & set(got)) / K)
            deep_short += len(got) < K
            deep_scanned.append(scanned)

        print(f"{held:>11} {held / N_SCOPES:>8.1%} {int(permitted.sum()):>15,} | "
              f"{np.mean(post_recall):>6.2f}  {post_short / N_QUERIES:>10.0%} | "
              f"{np.mean(deep_recall):>6.2f}  {deep_short / N_QUERIES:>10.0%}  "
              f"{np.mean(deep_scanned):>7,.0f} | {'1.00*':>10}")

    print("""
recall      share of the true permitted top-10 that came back
short-rate  share of queries that returned fewer than 10 results
scanned     average candidates examined by deepen+cap
*           assumed, not measured: exact search makes pre-filter recall 1.00 by
            construction; a filtered approximate index will be lower

What to take from it:
- Post-filter is fine when people see most of the corpus and collapses when they
  see a slice. Staff in one department of one tenant usually see a slice.
- Deepening helps but costs scan work in proportion to 1/selectivity, and a cap
  brings the starvation back for the narrowest principals.
- Pre-filtering on scope ids keeps recall (subject to the * above), and the filter
  is small: a principal holding 4 scopes sends 4 ids, not the ids of every chunk
  they can see. That is the practical payoff of exact-scope-id grants
  (HYPOTHESES.md H3) over expanding per-document permissions (SpiceDB
  LookupResources, OpenFGA ListObjects).
- Pre-filter is still re-checked on the way out (H1). The filter is for recall;
  the check is for authority. Under alternative A1 the check is re-derived live
  from the system of record, and the scope ids in the index are only a hint.""")


if __name__ == "__main__":
    main()
