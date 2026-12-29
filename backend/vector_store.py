from pathlib import Path
from qdrant_client import QdrantClient,models
from uuid import NAMESPACE_URL,uuid5
from pdf_loader  import load_pdf
from chunker  import chunk_pages
from embeddings import embed_document,embed_query

BASE = Path(__file__).parent
COLLECTION = "docmind_gemini2_768_v1"

def point_id(document_id:str,chunk:dict) ->str:

    key=(
        f"docmind:{document_id}:{chunk['page_number']}:"
        f"{chunk['chunk_number']}:{chunk['text']}"
    )

    return str(uuid5(NAMESPACE_URL,key))


def ingest(client:QdrantClient,document_id:str,chunks:list[dict])->list[str]:

    records = {
        point_id(document_id,c):c

        for c in chunks
    }

    ids = list(records)

    if not ids:
        return []

    existing = client.retrieve(
        collection_name=COLLECTION,
        ids=  ids,
        with_payload=False,
        with_vectors=False
    )

    saved = {str(point.id) for point in existing}

    for pid,chunk in records.items():
        if pid in saved:
            continue

        point = models.PointStruct(
            id=pid,
            vector=embed_document(chunk['text']),
            payload={
            **chunk,
            "document_id" : document_id
        }
    )

        client.upsert(
            collection_name=COLLECTION,
            points=[point],
            wait=True
    )

    print(f"Total : {len(ids)} | "
      f"New:  {len(ids)- len(saved)} | "
      f"Reused: {len(saved)}"
      )

    return ids


def search_documents(client:QdrantClient,question:str,ids:list[str],k:int=3)-> list[dict]:
    query_vector = embed_query(question)

    response = client.query_points(
        collection_name=COLLECTION,
        query=query_vector,
        query_filter=models.Filter(
            must=[
                models.HasIdCondition(has_id=ids)
            ]
        ),
        limit=k,
        with_payload=True,
        with_vectors=False

    )
    results = []

    for point in  response.points:

            results.append({
                **point.payload,
                "score":point.score
            })

    return results


def main():
    client= QdrantClient(path=str(BASE / ".qdrant"))

    try:

        if not client.collection_exists(COLLECTION):
            client.create_collection(
                                    collection_name=COLLECTION,

                                    vectors_config=models.VectorParams(
                                         size=768,
                                         distance=models.Distance.COSINE
                                     )

                                )


        pages = load_pdf(
            str(BASE / "documents" / "sample.pdf")
        )

        chunks = chunk_pages(
            pages,
            chunk_size=45,
            chunk_overlap=10
        )

        ids = ingest(
            client,
            "employee-policy",
            chunks
        )

        if not ids:
            print("No text to index.")
            return

        while True:
            question = input("\nAsk a question or type exit: ")

            if question.strip().lower() == "exit":
                break
            if not question.strip():
                continue

            results = search_documents(
                client,
                question,
                ids=ids,
                k=3
            )

            for result  in results:
                print(f"\nSource : {result['source']}")
                print(f"\npage : {result['page_number']}")
                print(f"\nscore : {result['score']:.4f}")
                print(f"\nText : {result['text']}")

    finally:
        client.close()

if __name__ == "__main__":
    main()