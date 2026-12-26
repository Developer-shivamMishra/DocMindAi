from langchain_text_splitters import RecursiveCharacterTextSplitter




def  chunk_pages(
        pages : list[dict],
        chunk_size : int = 1000,
        chunk_overlap : int = 150
)->list[dict]:

    splitter = RecursiveCharacterTextSplitter(
        chunk_size = chunk_size,
        chunk_overlap  = chunk_overlap
    )
    chunks = []

    for page in pages:
        if not page["text"].strip():
            continue

        parts  = splitter.split_text(page["text"])

        for number,part in enumerate(parts,start=1):
            chunks.append({
                "source":page["source"],
                "page_number":page["page_number"],
                "chunk_number":number,
                "text":part
            })
    return chunks