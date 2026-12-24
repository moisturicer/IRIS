"""The idempotency key of a chunk-and-embed job: record, extraction, strategy
and embedding space, which together determine the output.

``hashlib``, not ``hash()``: a per-process value would miss duplicates.
"""

import hashlib

# Without a separator ("ab", "c") and ("a", "bc") would be one job.
_SEPARATOR = "\x1f"


def ingestion_job_key(
    *, record_id: int, extraction_hash: str, strategy_id: str, space_id: int
) -> str:
    payload = _SEPARATOR.join(
        ["ingest-v1", str(record_id), extraction_hash, strategy_id, str(space_id)]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
