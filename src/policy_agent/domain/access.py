"""Who may read which clause: the AI Search filter on the caller's groups, and the check that the
model cites only clauses it was given."""

import uuid

from margin_copilot_shared.contracts import Citation
from pydantic import TypeAdapter, ValidationError

_CITATION = TypeAdapter(Citation)


def group_filter(group_ids: frozenset[str]) -> str:
    """OData filter for the caller's groups. IDs must be GUIDs, so nothing else reaches OData."""
    ids = ",".join(sorted(str(uuid.UUID(group_id)) for group_id in group_ids))
    return f"group_ids/any(g: search.in(g, '{ids}', ',')) and is_fixture eq false"


def keep_known(citations: list[str], known: set[str]) -> list[str]:
    """Cited clauses the model was given and the reply contract can carry (an indexed document
    with another ID, such as a test fixture, is dropped rather than failing the reply)."""
    cleaned = (citation.strip().strip("[]").strip() for citation in citations)
    return list(dict.fromkeys(c for c in cleaned if c in known and _contract_carries(c)))


def _contract_carries(citation: str) -> bool:
    try:
        _CITATION.validate_python(citation)
    except ValidationError:
        return False
    return True
