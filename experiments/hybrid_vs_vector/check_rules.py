"""Checks visible() and demote() against the edge cases the hypotheses name.

Plain asserts, no test runner needed:  python experiments/hybrid_vs_vector/check_rules.py
"""
from eval import demote, visible

P = {"tenant_id": "t1", "person_id": "p1", "scopes": ["scope:sales"], "policy_version": 1}


def chunk(grants, tenant="t1", status="approved", confidence="documented"):
    return {"tenant_id": tenant, "grants": grants,
            "provenance": {"status": status, "confidence": confidence}}


def check_visible():
    assert visible(P, chunk(["scope:sales"]))
    assert visible(P, chunk(["scope:sales", "scope:finance"]))
    cases = {
        "principal None": (None, chunk(["scope:sales"])),
        "chunk None": (P, None),
        "grants None": (P, chunk(None)),
        "grants missing": (P, {"tenant_id": "t1"}),
        "grants empty": (P, chunk([])),
        "grants is a string": (P, chunk("scope:sales")),
        "grant with trailing space": (P, chunk(["scope:sales "])),
        "one malformed grant among good ones": (P, chunk(["scope:sales", "scope: finance"])),
        "non-string grant": (P, chunk(["scope:sales", 7])),
        "other tenant": (P, chunk(["scope:sales"], tenant="t2")),
        "tenant missing": (P, {"grants": ["scope:sales"]}),
        "tenant empty on both": ({**P, "tenant_id": ""}, chunk(["scope:sales"], tenant="")),
        "principal scopes None": ({**P, "scopes": None}, chunk(["scope:sales"])),
        "principal scope with trailing space": ({**P, "scopes": ["scope:sales "]}, chunk(["scope:sales"])),
        "prefix is not inheritance": ({**P, "scopes": ["scope:sal"]}, chunk(["scope:sales"])),
    }
    for name, (principal, ch) in cases.items():
        assert visible(principal, ch) is False, name


def check_demote():
    chunks = {
        "current": chunk(["s"], confidence="verified"),
        "old": chunk(["s"], status="superseded"),
        "other": chunk(["s"]),
        "odd": chunk(["s"], status="unknown-label"),
    }
    # Superseded wins on raw relevance but must not beat the current version.
    ranked = [cid for cid, _ in demote([("old", 9.0), ("current", 8.9), ("other", 1.0)], chunks)]
    assert ranked.index("current") < ranked.index("old"), ranked
    # Only the relevance order matters, not the size of the gaps between scores. A
    # multiplicative weight fails this: it demotes across a 0.01% gap (typical of fused
    # scores) and not across a 10x gap (possible with BM25).
    for scores in ((100.0, 10.0, 1.0), (1.0001, 1.0, 0.9999), (0.0164, 0.0161, 0.0159)):
        scored = list(zip(("old", "current", "other"), scores))
        assert [c for c, _ in demote(scored, chunks)] == ranked, scores
    # Demoted, never dropped; scores are passed through unchanged.
    out = demote([("odd", 5.0), ("current", 4.0)], chunks)
    assert sorted(out) == sorted([("odd", 5.0), ("current", 4.0)])
    assert [c for c, _ in out] == ["current", "odd"]


if __name__ == "__main__":
    check_visible()
    check_demote()
    print("rules: all checks passed")
