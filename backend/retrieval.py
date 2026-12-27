from  embeddings import embed_document,embed_query
from  similarity import cosine_similarity


def build_index(chunks:list[dict])->list[tuple[dict,list[float]]]:

    return [
        (chunk,embed_document(chunk["text"]))
        for chunk in chunks
    ]


def search(
        question : str,
        index : list[tuple[dict,list[float]]],
        k: int = 3,
        min_score:float=0.65
) -> list[dict]:

    if k<1:
        raise ValueError("K  must be positive")

    if not -1 <= min_score <=1:
        raise ValueError("Invalid smimilarity threshold")
    if not index:
        return []

    query_vector = embed_query(question)
    results = []

    for chunk, vector in index:
        score= cosine_similarity(query_vector,vector)

        if  score<min_score:
            continue

        results.append({
            **chunk,
            "score":score
        })

    results.sort(
        key=lambda item:item["score"],
        reverse=True
    )

    return results[:k]