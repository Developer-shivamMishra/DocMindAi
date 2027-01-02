from uuid import NAMESPACE_URL,uuid5
from pymongo.database import Database
from embeddings import embed_query,embed_document

INDEX_NAME = "vector_index1"


def point_id(document_id: str, chunk: dict) -> str:
    key = (
        f"docmind:{document_id}:{chunk['page_number']}:"
        f"{chunk['chunk_number']}:{chunk['text']}"
    )
    return str(uuid5(NAMESPACE_URL, key))


def ingest(db: Database, document_id: str, chunks: list[dict]) -> list[str]:
    records = {point_id(document_id, chunk): chunk for chunk in chunks}
    ids = list(records)
    if not ids:
        return []

    saved = {
        row["_id"] for row in db.chunks.find({"_id": {"$in": ids}}, {"_id": 1})
    }
    for chunk_id, chunk in records.items():
        if chunk_id in saved:
            continue
        embedding = embed_document(chunk["text"])
        if len(embedding) != 768:
            raise ValueError("Atlas requires 768-dimensional embeddings")
        db.chunks.update_one(
            {"_id": chunk_id},
            {"$setOnInsert": {
                **chunk,
                "document_id": document_id,
                "embedding": embedding,
            }},
            upsert=True,
        )
    return ids


def search_documents(
    db: Database,
    question: str,
    ids: list[str],
    document_ids: list[str],
    k: int = 3
) -> list[dict]:

    if not ids or not document_ids:
        return []

    query_vector = embed_query(question)

    pipeline = [
        {
            "$vectorSearch": {
                "index": INDEX_NAME,
                "path": "embedding",
                "queryVector": query_vector,
                "numCandidates": k * 20,
                "limit": k,
                "filter": {
                    "document_id": {"$in": document_ids},
                    "_id": {"$in": ids}
                }
            }
        },
        {
            "$project": {
                "_id": 0,
                "source": 1,
                "page_number": 1,
                "chunk_number": 1,
                "text": 1,
                "document_id": 1,
                "score": {
                    "$meta": "vectorSearchScore"
                }
            }
        }
    ]

    return list(db.chunks.aggregate(pipeline))