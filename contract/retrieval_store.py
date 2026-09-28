"""First sketch of the retrieval seam. Illustrative, not final.

Every backend implements RetrievalStore, and callers never import a vendor client.
H-numbers refer to HYPOTHESES.md; A-numbers to the alternatives written beside them.
Anything marked OPTION is offered for comment, not assumed.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Protocol, Sequence


class Confidence(str, Enum):
    VERIFIED = "verified"
    DOCUMENTED = "documented"
    REPORTED = "reported"
    ASSUMED = "assumed"


class DocStatus(str, Enum):
    APPROVED = "approved"
    DRAFT = "draft"
    SUPERSEDED = "superseded"
    AI_DERIVED = "ai_derived"


@dataclass(frozen=True)
class Principal:
    tenant_id: str
    person_id: str
    scopes: frozenset[str]          # exact scope ids, no prefixes (H3); under A3, derived from capability profiles
    policy_version: int             # part of every cache key (H10); per-tenant counter under A10


@dataclass(frozen=True)
class Provenance:
    source_system: str              # "sharepoint", "erp", "call-recording", ...
    source_ref: str                 # document or record id in that system
    content_version: int
    confidence: Confidence
    status: DocStatus
    derived_from: tuple[str, ...] = ()   # every chunk id this was built from (H7)


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    tenant_id: str
    text: str
    grants: frozenset[str]          # empty or malformed means visible to nobody (H2); a recall hint only under A1
    identifiers: tuple[str, ...]    # job numbers, SKUs, part numbers (H8)
    provenance: Provenance


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    relevance: float                # primary sort key (H6); not comparable across retrievers
    rank_notes: tuple[str, ...] = field(default_factory=tuple)  # e.g. "demoted 3: superseded"


class Outcome(str, Enum):
    """H13. The three cases a caller must be able to tell apart.

    EMPTY never says whether matching material exists that the principal may not see:
    "nothing permitted matched" and "nothing matched" are deliberately the same answer.
    """
    OK = "ok"                       # at least one permitted, relevant hit
    EMPTY = "empty"                 # the query ran; nothing permitted was relevant (includes abstention)
    ERROR = "error"                 # the query did not complete; no hits, ever (H2)


@dataclass(frozen=True)
class QueryResult:
    outcome: Outcome
    hits: tuple[Hit, ...] = ()
    generation_id: str | None = None    # which index generation answered (OPTION, H14)
    error_code: str | None = None       # machine-readable, never contains content

    def __post_init__(self):
        if (self.outcome is Outcome.OK) != bool(self.hits):
            raise ValueError("OK needs hits; EMPTY and ERROR carry none")
        if (self.outcome is Outcome.ERROR) != (self.error_code is not None):
            raise ValueError("error_code is set exactly when outcome is ERROR")


@dataclass(frozen=True)
class RetrievalAudit:
    """H12. Ids only: the audit log must not become a second copy of the content."""
    at: datetime
    tenant_id: str
    person_id: str
    policy_version: int
    scopes_applied: frozenset[str]
    outcome: Outcome
    chunk_ids: tuple[str, ...]
    generation_id: str | None = None
    query_digest: str | None = None     # OPTION: a keyed hash of the query text rather than the text itself


class AuditSink(Protocol):
    def record(self, event: RetrievalAudit) -> None:
        """OPTION (open question): if recording fails, does the query return ERROR
        (fail closed on audit) or return its hits and queue the event for retry?"""


class Authoriser(Protocol):
    """A1 (alternative to H1 as written): recall proposes, the relational store authorises.

    Given candidate ids from the index, return the subset this principal may see,
    re-derived live from the system of record for grants. The index then holds nothing
    that decides access; any grants it carries are only a hint for pre-filtering.
    Must return an empty set, not raise, on any failure.
    """
    def authorise(self, principal: Principal, chunk_ids: Sequence[str]) -> frozenset[str]: ...


class GenerationState(str, Enum):
    BUILDING = "building"           # being filled; never queried
    ACTIVE = "active"               # the one generation a tenant's queries read
    DRAINING = "draining"           # replaced; kept until in-flight reads and caches expire
    RETIRED = "retired"             # deleted, or ready to be


@dataclass(frozen=True)
class IndexGeneration:
    """OPTION (H14). A re-embedding or re-chunking builds a new generation beside the live
    one; switching is a single pointer change per tenant, and cache keys include it."""
    generation_id: str
    tenant_id: str
    embedding_model: str            # provider/model/version, including tenant-brought models
    chunking_version: str
    state: GenerationState
    created_at: datetime


class RetrievalStore(Protocol):
    def upsert(self, chunks: Sequence[Chunk]) -> None:
        """Chunks with empty or malformed grants are accepted and stored, but never returned."""

    def delete_source(self, tenant_id: str, source_system: str, source_ref: str) -> int:
        """Remove every chunk for one source record, and mark chunks derived from it for
        rebuild (H7). Returns the count removed."""

    def query(self, principal: Principal, text: str, k: int = 10) -> QueryResult:
        """Implementations must:
        - filter by principal.tenant_id, always (H5);
        - pre-filter by grants intersecting principal.scopes, for recall;
        - re-check every hit before returning (H1), with the grants on the chunk or,
          under A1, through an Authoriser;
        - return Outcome.ERROR with no hits on any internal error, including a partial
          result (H2);
        - rank by relevance, then demote by whole positions within the shortlist (H6);
        - send one RetrievalAudit per call, whatever the outcome (H12).
        """


class GenerationalStore(RetrievalStore, Protocol):
    """OPTION (H14). Only for backends that support side-by-side rebuilds."""

    def begin_generation(self, tenant_id: str, embedding_model: str, chunking_version: str) -> IndexGeneration: ...

    def activate(self, generation_id: str) -> None:
        """Atomically make this generation ACTIVE and the previous one DRAINING."""

    def retire(self, generation_id: str) -> None: ...
