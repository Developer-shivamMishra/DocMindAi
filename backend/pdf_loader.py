import pymupdf

with pymupdf.open("documents/sample.pdf") as doc:
    print(f"Total pages : {doc.page_count}")
    print(f"MetaData : {doc.metadata}")
