from collections.abc import Iterator, Sequence
from typing import TypeVar

T = TypeVar("T")

# Stay well below PostgreSQL's 65535 bind-parameter limit on multi-row INSERTs.
UPSERT_BATCH_SIZE = 500


def batched(rows: Sequence[T], batch_size: int = UPSERT_BATCH_SIZE) -> Iterator[Sequence[T]]:
    for start in range(0, len(rows), batch_size):
        yield rows[start : start + batch_size]
