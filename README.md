# retrieval-access-questions

Open questions, a prior-art scan and two small runnable experiments on one problem: permission-aware retrieval for a governed, multi-tenant layer between a company's systems and the AI tools its staff use.

Copyright 2026 Sterling Industrial Group Limited (trading as Fractional Direct). Published for open comment; see [Licence](#licence).

## The problem

A business wants its staff to use AI tools (Claude, ChatGPT, Copilot and so on) against its own knowledge: procedures, job notes, quotes, call transcripts, system documentation, alongside live ERP and CRM data. Something between those systems and the tools has to find material by meaning and by exact identifier, for many tenants at once, without ever handing a person something they are not entitled to see, and every tenant, person, role and tool call has to be scoped and audited.

The retrieval part of that is the subject here: where organisational knowledge is kept, how it is found, and how access is enforced on the way out.

## What this repo is

An exploration, published so people who have built this kind of thing can say what is wrong with it. The rules in `HYPOTHESES.md` are working hypotheses, not decisions, and where there is a credible alternative it is written out beside them. Nothing here is a final architecture, and it is deliberately small.

| File | What it is |
|---|---|
| `HYPOTHESES.md` | The rules the sketch is built on, each testable, with alternatives beside them. Start here. |
| `PRIOR_ART.md` | The scan: engines, permission-aware retrieval, parsing, whole platforms, evaluation, market references, and the gaps that look open. |
| `QUESTIONS.md` | Seventeen numbered questions where an outside opinion is wanted. |
| `contract/retrieval_store.py` | A first sketch of the interface every retrieval backend would sit behind, with options marked as options. |
| `experiments/grant_starvation.py` | Shows why filtering after retrieval fails when a person can see only a small slice of the corpus. |
| `experiments/hybrid_vs_vector/` | Spec, scoring harness and rule checks for comparing vector-only, keyword-only and hybrid retrieval under grants. Keyword baseline included. |
| `fixtures/` | A synthetic corpus for a fictional joinery manufacturer and a second fictional tenant, with grants, look-alike identifiers and a superseded document. |

## Running it

```bash
python -m pip install -r requirements.txt
python experiments/grant_starvation.py
python experiments/hybrid_vs_vector/eval.py          # runs the BM25 baseline
python experiments/hybrid_vs_vector/check_rules.py   # edge cases for visible() and demote()
python fixtures/build_fixtures.py                    # only if you change the fixtures
```

Python 3.10+ and numpy. No API keys, no network, no `.env`. Please keep it that way in anything you contribute (H9).

## How to review

1. Read `HYPOTHESES.md` first. It explains most of the choices in the rest.
2. Skim `PRIOR_ART.md`. Say what is missing, wrong or out of date. Every line carries an evidence grade, and anything graded "To verify" is fair game.
3. Run the experiments and read the numbers.
4. Answer whatever you like from `QUESTIONS.md`. Short answers are fine.

## How to comment

- **GitHub Discussions** on this repository, one thread per question number in `QUESTIONS.md` (for example "Q7: hybrid inside the engine or beside it"). For a hypothesis or a prior-art line, start a thread named after it ("H6", "PRIOR_ART: OpenFGA").
- **Email:** daniel@fractional.direct
- **LinkedIn:** https://www.linkedin.com/in/dancurrie86
- The comment window closes **20 October 2026**. Comments after that are still read; they just may not make the first revision.

## Licence

- **Code** (every `.py` file) is licensed under the Apache License 2.0. See `LICENSE` and `NOTICE`.
- **Documentation and fixture prose** (every `.md` file, and the invented corpus, principals and queries in `fixtures/*.jsonl` and `fixtures/*.json`) is licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). See `LICENSE-docs`.

The fixture text also appears inside `fixtures/build_fixtures.py`, which is code; either licence covers reuse of it.

Copyright 2026 Sterling Industrial Group Limited (trading as Fractional Direct).
