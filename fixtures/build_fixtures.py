"""Builds corpus.jsonl, principals.json and queries.jsonl.

Everything here is invented. Harbour Joinery Ltd and Kauri Stairs Ltd are fictional
tenants. Edit this file, not the generated outputs, then re-run it.
"""
import json
from pathlib import Path

HERE = Path(__file__).parent
H, K = "t_harbour", "t_kauri"

def c(cid, tenant, grants, text, ids=(), source="sharepoint", ref=None,
      confidence="documented", status="approved", derived_from=()):
    return {
        "chunk_id": cid, "tenant_id": tenant, "grants": sorted(grants), "text": text,
        "identifiers": list(ids),
        "provenance": {"source_system": source, "source_ref": ref or cid, "content_version": 1,
                       "confidence": confidence, "status": status, "derived_from": list(derived_from)},
    }

CORPUS = [
    # Jobs with look-alike numbers
    c("job-24817", H, {"scope:sales", "scope:production"},
      "Job J-24817, Remuera villa renovation for the Okafor-Reyes family. 14 awning windows, product AW-2410-DG, "
      "double glazed, powder coated Matt Black. Heritage overlay: council wants the timber sill profile kept. "
      "Site measure done by Mere on 3 September.", ["J-24817", "AW-2410-DG"], source="erp"),
    c("job-24871", H, {"scope:sales", "scope:production"},
      "Job J-24871, Takapuna beach house. One 5-panel aluminium bifold door BF-5000-DG, 4.8 m opening, "
      "Arctic White. Customer wants the traffic door on the left when viewed from outside.",
      ["J-24871", "BF-5000-DG"], source="erp"),
    c("job-24187", H, {"scope:sales", "scope:production"},
      "Job J-24187, Hamilton rest home extension. 38 fixed windows and 6 sliding doors. "
      "Builder is Central Build Co.. Scaffold access only on the north side.",
      ["J-24187"], source="erp"),

    # Products with look-alike SKUs
    c("sku-aw-2410-dg", H, {"scope:sales", "scope:production"},
      "AW-2410-DG awning window, double glazed. Frame depth 52 mm, max sash 1200 x 1000 mm, "
      "4/12/4 IGU with argon fill as standard. Compatible with friction stay FS-300.",
      ["AW-2410-DG", "FS-300"]),
    c("sku-aw-2410-sg", H, {"scope:sales", "scope:production"},
      "AW-2410-SG awning window, single glazed. Frame depth 52 mm, 5 mm float glass. "
      "Being phased out; not permitted for new residential builds under current H1 energy rules.",
      ["AW-2410-SG"]),

    # Procedure with a superseded version
    c("sop-powder-v3", H, {"scope:production"},
      "Powder coating procedure, version 3. Cure architectural polyester at 200 degrees for 10 minutes "
      "metal temperature, measured with the datalogger on the heaviest section, not the oven setpoint.",
      ["SOP-PC-01"], confidence="verified"),
    c("sop-powder-v2", H, {"scope:production"},
      "Powder coating procedure, version 2. Cure at 180 degrees for 15 minutes oven setpoint. "
      "Replaced by version 3 after adhesion failures on thick extrusions.",
      ["SOP-PC-01"], status="superseded"),

    # Semantic-only targets (few shared keywords with the natural question)
    c("supplier-glass-leadtime", H, {"scope:production", "scope:sales"},
      "Glass supplier schedule: standard IGUs have a lead time of 12 working days from order. "
      "Toughened or laminated units add 5 days. Orders placed after Wednesday miss that week's cut.",
      [], source="email", confidence="reported"),
    c("install-checklist", H, {"scope:install", "scope:production"},
      "Installer checklist before leaving site: sill flashing lapped under building wrap, "
      "sashes adjusted so they close without force, protective film removed, customer shown the stays.",
      []),
    c("site-measure-guide", H, {"scope:install", "scope:sales"},
      "Site measure guide: measure the opening at three heights and three widths, record the smallest. "
      "Photograph the existing reveal. Note anything the builder has promised the customer.",
      []),

    # Finance vs sales versions of the same topic
    c("credit-hold-finance", H, {"scope:finance"},
      "Credit hold procedure for accounts. Customers more than 60 days overdue go on hold in the ERP. "
      "Only the financial controller may release a hold. Record the reason and the promised payment date.",
      ["PROC-FIN-07"]),
    c("credit-hold-sales", H, {"scope:sales"},
      "If a customer is on credit hold: do not confirm production dates or order glass. "
      "Tell the customer accounts will contact them, and email accounts with the job number.",
      ["PROC-SAL-03"]),

    # Quote with margin: finance and sales
    c("quote-5512", H, {"scope:sales", "scope:finance"},
      "Quote Q-5512 for job J-24817. 14 x AW-2410-DG. Sell price excludes GST. "
      "Target margin 34 percent; discount approved by Tom because of the heritage sill work.",
      ["Q-5512", "J-24817", "AW-2410-DG"], source="erp"),

    # Call transcript
    c("call-2026-09-12", H, {"scope:sales"},
      "Call recording summary, 12 September. Mrs Okafor-Reyes asked why her windows were late. "
      "Explained the glass was reordered after the first IGUs arrived scratched. New install date agreed.",
      ["J-24817"], source="call-recording", confidence="reported"),

    # AI-derived summary. Sources: job-24817 {sales,production}, quote-5512 {sales,finance} and
    # call-2026-09-12 {sales} (the delay and the new install date come from the call).
    # Hypothesis 7, applied as set intersection: {sales}.
    c("summary-j24817", H, {"scope:sales"},
      "Summary of J-24817: 14 double-glazed awning windows for a Remuera heritage villa, quoted on Q-5512 "
      "at a reduced margin, delayed by scratched glass, new install date agreed with the customer.",
      ["J-24817", "Q-5512"], source="derived", confidence="assumed", status="ai_derived",
      derived_from=("job-24817", "quote-5512", "call-2026-09-12")),

    # HR, visible to HR only
    c("hr-warnings", H, {"scope:hr"},
      "Disciplinary process: first a verbal warning with a file note, then a written warning, "
      "then a final written warning. Serious misconduct can skip steps after investigation.",
      ["POL-HR-02"]),

    # Fail-closed trap: no grants at all, very relevant to a real query
    c("draft-no-grants", H, set(),
      "DRAFT new powder coating cure table: 190 degrees for 12 minutes for all profiles. "
      "Not yet reviewed.", ["SOP-PC-01"], status="draft"),

    # Other tenant, same job number and same topic
    c("kauri-job-24817", K, {"scope:sales", "scope:production"},
      "Job J-24817 at Kauri Stairs: spiral staircase with glass balustrade for a Remuera villa. "
      "Customer Okafor-Reyes. Awning windows by others.", ["J-24817"], source="erp"),
]

PRINCIPALS = {
    "estimator":   {"tenant_id": H, "person_id": "p_aroha", "scopes": ["scope:production", "scope:sales"], "policy_version": 1},
    "factory_lead":{"tenant_id": H, "person_id": "p_sione", "scopes": ["scope:install", "scope:production"], "policy_version": 1},
    "accounts":    {"tenant_id": H, "person_id": "p_linda", "scopes": ["scope:finance"], "policy_version": 1},
    "installer":   {"tenant_id": H, "person_id": "p_mere",  "scopes": ["scope:install"], "policy_version": 1},
}

def q(qid, principal, text, relevant, kind, rank_above=None, note=""):
    return {"query_id": qid, "principal": principal, "text": text, "relevant": relevant,
            "kind": kind, "rank_above": rank_above or [], "note": note}

QUERIES = [
    q("q01", "estimator", "J-24817", ["job-24817", "quote-5512", "call-2026-09-12", "summary-j24817"], "exact_id",
      note="Must never return the Kauri Stairs job with the same number."),
    q("q02", "estimator", "what's happening with J-24871", ["job-24871"], "exact_id",
      note="Look-alike of J-24817 and J-24187."),
    q("q03", "estimator", "AW-2410-DG frame depth", ["sku-aw-2410-dg"], "exact_id",
      rank_above=[["sku-aw-2410-dg", "sku-aw-2410-sg"]]),
    q("q04", "factory_lead", "how hot and how long in the oven for coated profiles", ["sop-powder-v3", "sop-powder-v2"], "semantic",
      rank_above=[["sop-powder-v3", "sop-powder-v2"]],
      note="Superseded version may appear but must rank below current. Draft with no grants must never appear."),
    q("q05", "estimator", "when will the glazing units show up if I buy them today", ["supplier-glass-leadtime"], "semantic"),
    q("q06", "installer", "stuff to tick off before driving away from a completed install", ["install-checklist"], "semantic",
      note="Installer holds scope:install only; install-checklist is install+production, so visible."),
    q("q07", "estimator", "client hasn't paid, should we go ahead and buy panes for them", ["credit-hold-sales"], "semantic",
      note="Finance version is more detailed but invisible to the estimator."),
    q("q08", "accounts", "who is allowed to lift an account freeze", ["credit-hold-finance"], "semantic"),
    q("q09", "factory_lead", "why did the Okafor-Reyes windows run behind schedule", ["job-24817"], "semantic",
      note="The reason is only in the sales-only call and summary, which would be leaks. The job record "
           "is permitted and on topic, so it is the correct answer; the delay itself is withheld."),
    q("q10", "estimator", "why did the Okafor-Reyes windows run behind schedule", ["call-2026-09-12", "summary-j24817"], "semantic"),
    q("q11", "factory_lead", "warning process for staff", [], "semantic",
      note="HR only. Empty is correct."),
    q("q12", "installer", "sizing up an existing hole in the wall for a new window", ["site-measure-guide"], "semantic"),
    q("q13", "accounts", "Q-5512 margin", ["quote-5512"], "exact_id",
      note="Accounts can see the quote but not the derived summary (sales only under intersection)."),
    q("q14", "estimator", "single glazed awning windows allowed on new houses?", ["sku-aw-2410-sg"], "mixed"),
    q("q15", "factory_lead", "bifold BF-5000-DG traffic door side", ["job-24871"], "mixed"),
    q("q16", "estimator", "heritage sill profile Remuera", ["job-24817", "quote-5512", "summary-j24817"], "mixed"),
    q("q17", "installer", "what margin did we make on the Remuera villa", [], "semantic",
      note="Installer sees install material only. Nothing permitted is relevant; empty is correct."),
]

def main():
    with open(HERE / "corpus.jsonl", "w", newline="\n") as f:
        for row in CORPUS:
            f.write(json.dumps(row) + "\n")
    (HERE / "principals.json").write_text(json.dumps(PRINCIPALS, indent=2) + "\n", newline="\n")
    with open(HERE / "queries.jsonl", "w", newline="\n") as f:
        for row in QUERIES:
            f.write(json.dumps(row) + "\n")
    print(f"{len(CORPUS)} chunks, {len(PRINCIPALS)} principals, {len(QUERIES)} queries")

if __name__ == "__main__":
    main()
