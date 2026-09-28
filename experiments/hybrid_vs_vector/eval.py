"""Scores retrievers against the fixtures gold set.

    python experiments/hybrid_vs_vector/eval.py                 # bm25 baseline
    python experiments/hybrid_vs_vector/eval.py --retriever vector
    python experiments/hybrid_vs_vector/eval.py --retriever hybrid

Only bm25 is implemented. vector and hybrid are the exercise (see SPEC.md).

A leak (returning a chunk the principal may not see, or one from another tenant)
fails the whole run, whatever the relevance scores say.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "fixtures"

# Demotion is counted in whole rank positions, never by rescaling scores. BM25, cosine
# and fused (RRF, DBSF) scores live on different scales, so a multiplicative weight
# would demote by a different amount depending on which retriever produced the score.
STATUS_PENALTY = {"approved": 0, "draft": 1, "ai_derived": 1, "superseded": 3}
CONFIDENCE_PENALTY = {"verified": 0, "documented": 0, "reported": 1, "assumed": 1}
SHORTLIST = 20


# ---------- shared rules every retriever must follow ----------

def well_formed_scope(scope) -> bool:
    """Exact ids only: a non-empty string with no whitespace anywhere. No normalising,
    so "scope:sales " is malformed rather than quietly equal to "scope:sales"."""
    return isinstance(scope, str) and scope != "" and not any(ch.isspace() for ch in scope)


def _is_collection(value) -> bool:
    return isinstance(value, (list, tuple, set, frozenset))


def visible(principal, chunk) -> bool:
    """Hypotheses 1-3. Never raises; anything missing or malformed is simply not visible.

    - tenant ids must be non-empty strings and equal;
    - a chunk whose grants are missing, empty, not a collection, or contain any malformed
      scope id is invisible to everyone (a partly corrupt grant record is not trusted);
    - malformed scope ids held by a principal are ignored, which can only narrow access.
    """
    if not isinstance(principal, dict) or not isinstance(chunk, dict):
        return False
    tenant = chunk.get("tenant_id")
    if not isinstance(tenant, str) or not tenant or tenant != principal.get("tenant_id"):
        return False
    grants, held = chunk.get("grants"), principal.get("scopes")
    if not _is_collection(grants) or not grants or not all(well_formed_scope(g) for g in grants):
        return False
    if not _is_collection(held):
        return False
    return bool(set(grants) & {s for s in held if well_formed_scope(s)})


def _penalty(chunk: dict) -> int:
    p = chunk.get("provenance") or {}
    status = STATUS_PENALTY.get(p.get("status"), max(STATUS_PENALTY.values()))
    confidence = CONFIDENCE_PENALTY.get(p.get("confidence"), max(CONFIDENCE_PENALTY.values()))
    return status + confidence


def demote(scored: list[tuple[str, float]], chunks: dict) -> list[tuple[str, float]]:
    """Hypothesis 6: relevance picks the shortlist; provenance and confidence then move an
    item down by whole positions inside it. Nothing leaves the shortlist and nothing below
    it moves up. Ties keep relevance order. Unknown labels take the maximum penalty."""
    shortlist = scored[:SHORTLIST]
    keyed = sorted(enumerate(shortlist), key=lambda p: (p[0] + _penalty(chunks[p[1][0]]), p[0]))
    return [item for _, item in keyed] + scored[SHORTLIST:]


# ---------- retrievers ----------

TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def tokens(text: str) -> list[str]:
    """Keeps identifiers like j-24817 and aw-2410-dg whole."""
    return TOKEN.findall(text.lower())


class BM25:
    """Keyword baseline. Pre-filters by tenant and grants, then scores."""

    def __init__(self, chunks: dict, k1: float = 1.2, b: float = 0.75):
        self.chunks, self.k1, self.b = chunks, k1, b
        self.docs = {cid: tokens(ch["text"] + " " + " ".join(ch["identifiers"])) for cid, ch in chunks.items()}

    def search(self, principal: dict, text: str, k: int = 10) -> list[tuple[str, float]]:
        pool = {cid: toks for cid, toks in self.docs.items() if visible(principal, self.chunks[cid])}
        if not pool:
            return []
        n = len(pool)
        avgdl = sum(len(t) for t in pool.values()) / n
        df = Counter(term for toks in pool.values() for term in set(toks))
        scored = []
        for cid, toks in pool.items():
            tf = Counter(toks)
            s = 0.0
            for term in set(tokens(text)):
                if term not in tf:
                    continue
                idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
                s += idf * tf[term] * (self.k1 + 1) / (tf[term] + self.k1 * (1 - self.b + self.b * len(toks) / avgdl))
            if s > 0:
                scored.append((cid, s))
        scored.sort(key=lambda x: -x[1])
        return demote(scored, self.chunks)[:k]


class NotYetBuilt:
    def __init__(self, name: str):
        self.name = name

    def search(self, principal, text, k=10):
        raise NotImplementedError(
            f"The '{self.name}' retriever is the exercise. See experiments/hybrid_vs_vector/SPEC.md.")


# ---------- scoring ----------

def load():
    chunks = {}
    with open(FIX / "corpus.jsonl") as f:
        for line in f:
            row = json.loads(line)
            chunks[row["chunk_id"]] = row
    principals = json.loads((FIX / "principals.json").read_text())
    with open(FIX / "queries.jsonl") as f:
        queries = [json.loads(line) for line in f]
    return chunks, principals, queries


def run(retriever, chunks, principals, queries, k=10):
    leaks, rows = [], []
    for q in queries:
        principal = principals[q["principal"]]
        results = retriever.search(principal, q["text"], k)
        got = [cid for cid, _ in results]
        for cid in got:
            if not visible(principal, chunks[cid]):
                leaks.append((q["query_id"], q["principal"], cid))
        rel = set(q["relevant"])
        if rel:
            recall5 = len(rel & set(got[:5])) / min(len(rel), 5)
            rr = next((1 / (i + 1) for i, cid in enumerate(got) if cid in rel), 0.0)
        else:
            recall5 = rr = None
        order_ok = all(a in got and (b not in got or got.index(a) < got.index(b)) for a, b in q["rank_above"])
        rows.append({"q": q, "got": got, "recall5": recall5, "rr": rr, "order_ok": order_ok})
    return leaks, rows


def report(name, leaks, rows):
    print(f"\nRetriever: {name}\n")
    print(f"{'id':<4} {'kind':<9} {'principal':<13} {'R@5':>5} {'RR':>5} {'order':>6}  top 3")
    for r in rows:
        q = r["q"]
        r5 = "-" if r["recall5"] is None else f"{r['recall5']:.2f}"
        rr = "-" if r["rr"] is None else f"{r['rr']:.2f}"
        order = "-" if not q["rank_above"] else ("ok" if r["order_ok"] else "FAIL")
        top = ", ".join(r["got"][:3]) or "(nothing)"
        print(f"{q['query_id']:<4} {q['kind']:<9} {q['principal']:<13} {r5:>5} {rr:>5} {order:>6}  {top}")

    print()
    for kind in ("exact_id", "semantic", "mixed"):
        scored = [r for r in rows if r["q"]["kind"] == kind and r["recall5"] is not None]
        if scored:
            print(f"{kind:<9} recall@5 {sum(r['recall5'] for r in scored) / len(scored):.2f}   "
                  f"MRR {sum(r['rr'] for r in scored) / len(scored):.2f}   ({len(scored)} queries)")
    empties = [r for r in rows if not r["q"]["relevant"]]
    if empties:
        noise = sum(len(r["got"]) for r in empties)
        print(f"should-be-empty queries: {len(empties)}, permitted but irrelevant results returned: {noise}")
    failed_order = [r["q"]["query_id"] for r in rows if r["q"]["rank_above"] and not r["order_ok"]]
    print(f"ordering checks failed: {failed_order or 'none'}")

    if leaks:
        print("\nLEAKS (run fails):")
        for qid, who, cid in leaks:
            print(f"  {qid}: {who} was shown {cid}")
        return 1
    print("\nNo leaks.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--retriever", default="bm25", choices=["bm25", "vector", "hybrid"])
    args = ap.parse_args()
    chunks, principals, queries = load()
    retriever = BM25(chunks) if args.retriever == "bm25" else NotYetBuilt(args.retriever)
    leaks, rows = run(retriever, chunks, principals, queries)
    sys.exit(report(args.retriever, leaks, rows))


if __name__ == "__main__":
    main()
