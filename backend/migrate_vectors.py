import os

from contextlib import closing
from qdrant_client import QdrantClient
from database import create_mongo_client
from vector_store import BASE,COLLECTION

def migrate_vectors():

    mongo =create_mongo_client()
    db= mongo[os.environ["MONGODB_DB"]]

    try:

        with closing(QdrantClient(
            path=str(BASE / ".qdrant")
        ))as  qdrant:

            total = 0

            for document in db.documents.find({}):
                points = qdrant.retrieve(
                    collection_name =COLLECTION,
                    ids=document["chunk_ids"],
                    with_vectors = True,
                    with_payload = True
                )

                if len(points) != len(document["chunk_ids"]):
                    raise RuntimeError("Missing vectors in qdrant")

                for point in points:

                    record = {
                        **point.payload,
                        "_id":str(point.id),
                        "embedding":point.vector
                    }

                    db.chunks.replace_one(
                        {"_id":str(point.id)},
                        record,
                        upsert=True
                    )

                    total +=1

            print(f"Total migrated chunks: {total}")

    finally:
        mongo.close()

if __name__ == "__main__":
    migrate_vectors()
