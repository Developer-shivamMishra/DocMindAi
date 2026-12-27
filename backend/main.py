import httpx2
from pathlib import  Path
from pprint import pprint
from embeddings import embed_document
from embeddings import embed_document,embed_query
from  similarity import cosine_similarity
import  pymupdf

from pdf_loader import  load_pdf
from chunker import chunk_pages
from retrieval import  build_index,search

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

    chunks.extend([
        {
            "source":"done",
            "page_number":1,
            "chunk_number":1,
            "text":"The office cafeteria server lunch at noon."
         },
          {
            "source": "demo",
            "page_number": 2,
            "chunk_number": 1,
            "text": "Parking permits expire in June."
        }
    ])


    print(f"Total chunks : {len(chunks)}")
    print(f"Generating document embeddings....")

    try:
         index = build_index(chunks)

    except(httpx2.ConnectError,httpx2.TimeoutException):
        print("Could  not reach gemini while building the index, Try agin later")
        return


    print("Document index created succsfully.")

    while True:
        question = input("\n Ask a question or type exit : ")

        if question.strip().lower() =="exit":
            break

        if not question.strip():
            continue

        try:
            results = search(question, index, k=2,min_score=0.65)

            if not results:
                print("No relevant evidence found in the documents")
                continue

        except (httpx2.ConnectError, httpx2.TimeoutException):
            print("Could not reach Gemini. Please repeat your question.")
            continue

        pprint(results,sort_dicts=False)



if __name__ == "__main__":
    main()
