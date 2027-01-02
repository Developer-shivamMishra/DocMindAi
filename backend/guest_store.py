"""Short-lived, process-local demo data. No database or file storage."""
import asyncio
from array import array
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from math import hypot, sumprod
from threading import Lock
from time import monotonic

from fastapi import HTTPException
from embeddings import embed_document, embed_query

IDLE_SECONDS = 15 * 60
_active = OrderedDict()
_lock = Lock()


def unit_vector(values):
    norm = hypot(*values) or 1
    return array("f", (value / norm for value in values))


@dataclass
class GuestWorkspace:
    touched: float = field(default_factory=monotonic)
    documents: dict = field(default_factory=dict)
    vectors: dict = field(default_factory=dict)
    history: deque = field(default_factory=lambda: deque(maxlen=30))

    def add(self, document, chunks):
        if sum(map(len, self.vectors.values())) + len(chunks) > 100:
            raise HTTPException(413, "Guest workspace full. Refresh to start over.")
        vectors = [(unit_vector(embed_document(c["text"])), c) for c in chunks]
        self.vectors[document["_id"]] = vectors
        self.documents[document["_id"]] = document

    def search(self, question, selected):
        query = unit_vector(embed_query(question))
        ranked = [
            {**chunk, "score": sumprod(query, vector)}
            for doc_id in selected for vector, chunk in self.vectors[doc_id]
        ]
        return sorted(ranked, key=lambda row: row["score"], reverse=True)[:3]


def _expire(now):
    while _active and next(iter(_active.values())).touched + IDLE_SECONDS <= now:
        _active.popitem(last=False)


async def cleanup_guests():
    while True:
        await asyncio.sleep(30)
        with _lock:
            _expire(monotonic())


def workspace(owner, *, create=False):
    if not owner.startswith("guest:"):
        return None
    with _lock:
        now = monotonic()
        _expire(now)
        if owner not in _active:
            if not create:
                return GuestWorkspace()
            if len(_active) >= 32:
                _active.popitem(last=False)
            _active[owner] = GuestWorkspace()
        _active.move_to_end(owner)
        _active[owner].touched = now
        return _active[owner]
