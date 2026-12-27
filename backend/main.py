from pathlib import  Path
from pprint import pprint
from embeddings import embed_document
from embeddings import embed_document,embed_query
from  similarity import cosine_similarity
import  pymupdf

from pdf_loader import  load_pdf
from chunker import chunk_pages

def main():
    file_path = Path(__file__).parent / "documents" / "sample.pdf"

    try:
        pages = load_pdf(str(file_path))

    except pymupdf.FileNotFoundError:
        print(f"File not found : {file_path}")
        return

    except pymupdf.FileDataError:
        print(f"Empty or damaged PDF : {file_path.name}")
        return
    except ValueError as error:
        print(error)
        return

    chunks = chunk_pages(pages)

    if not chunks:
        print("No chunks available for emebedding.")
        return

    first_chunk= chunks[0]

    vector = embed_document(first_chunk["text"])

    question = "How far is advance must I tell my employer I'm quitting?"
    query_vector  = embed_query(question)

    unrelated = embed_document("The office cafateria serves lunch at noon.")

    policy_score = cosine_similarity(query_vector,vector)
    cafeteria_score=cosine_similarity(query_vector,unrelated)

    print(f"Question: {question}")
    print(f"Query dimensions: {len(query_vector)}")
    print(f"Policy similarity: {policy_score:.4f}")
    print(f"Cafeteria similarity: {cafeteria_score:.4f}")

    print(f"chunk text : {first_chunk['text']}")
    print(f"vector dimenstaions: {len(vector)}")
    print(f"first 10 values : {vector[:10]}")



if __name__ == "__main__":
    main()
