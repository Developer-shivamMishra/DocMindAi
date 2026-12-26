import pymupdf

with pymupdf.open("documents/sample.pdf") as doc:
    print(f"Total pages : {doc.page_count}")

    for page in doc:
        page_number = page.number + 1
        text  = page.get_text().strip()

        print(f"\nPage {page_number}")
        print(text or "[No extractable text]")