"""The hash tying a ``ChunkSet`` to the extraction it came from.

Unlike ``chunkset_hash``, it covers regions: an extractor upgrade that moves
boxes must invalidate old chunk sets, or citations point at stale coordinates.
"""

import hashlib
import json

from apps.ai.chunking.document import NormalizedDocument

from .serialization import document_to_json


def extraction_hash(document: NormalizedDocument) -> str:
    """SHA-256 over the persisted serialized form."""
    payload = json.dumps(
        document_to_json(document),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
