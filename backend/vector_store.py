from pathlib import Path
from google.genai import errors
from qdrant_client import QdrantClient,models
from uuid import NAMESPACE_URL,uuid5
from pdf_loader  import load_pdf
from chunker  import chunk_pages
from embeddings import embed_document,embed_query
from generation import generate_answer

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


def search_documents(client:QdrantClient,question:str,ids:list[str],document_ids:list[str],k:int=3)-> list[dict]:

    if not ids or not document_ids:
        return []
    query_vector = embed_query(question)

    response = client.query_points(
        collection_name=COLLECTION,
        query=query_vector,
        query_filter=models.Filter(
            must=[
                models.HasIdCondition(has_id=ids),
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchAny(any=document_ids)
                )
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


        documents = {
            "employee":"sample.pdf",
            "contractor": "contractor.pdf"
        }

        ids= []

        for document_id,filename in documents.items():

            pages= load_pdf(
            str(BASE/"documents" /filename)
            )

            chunks = chunk_pages(
            pages
            )

            ids.extend(ingest(
            client,
            document_id,
            chunks
            ))

        if not ids:
            print("No text to index.")
            return

        while True:
            question = input("\nAsk a question or type exit: ")

            if question.strip().lower() == "exit":
                break
            if not question.strip():
                continue

            scope = input("Search employee, contractor or all: ").strip().lower()

            if scope != "all" and scope not in documents:
                print("Unknown selection")
                continue

            selected= (
                list(documents)
                if scope == "all"
                else [scope]
            )

            results  =search_documents(
                client,
                question,
                ids,
                selected,
                k=3
            )
            if not  results:
                print ("No  chunks in the selected documents")
                continue

            try:
                 response = generate_answer(question, results)

            except errors.ServerError as error:
                 print(f"\nGemini unavailable ({error.code}). Try again later.")
                 continue

            print("\nAnswer",response["answer"])

            for source in response["sources"]:
                print(
                    f"Source :{source['source']}"
                    f"| Page: {source['page_number']}"
                )

    finally:
        client.close()

if __name__ == "__main__":
    main()
