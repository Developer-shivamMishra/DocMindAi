import os
from  pathlib import Path

from dotenv import load_dotenv
from google  import genai
from google.genai import types


load_dotenv(Path(__file__).with_name(".env"))

def _embed(text:str) -> list[float]:

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise  RuntimeError("Set api_key")

    with genai.Client(api_key = api_key) as client:

        result = client.models.embed_content(
            model="gemini-embedding-2",
            contents=text,
            config=types.EmbedContentConfig(
                output_dimensionality=768
            )
        )

    if not result.embeddings or  not  result.embeddings[0].values:
        raise ValueError("Gemini returend no vecotr")

    return result.embeddings[0].values


def embed_document(text:str)-> list[float]:

    if not text.strip():
        raise ValueError("Cannot embed empty text.")

    return _embed(f"title: none | text: {text}")

def embed_query(question: str) -> list[float]:

    if not question.strip():
        raise ValueError("Cannot embed an empty question.")

    return _embed(f"task: question answering | query: {question}")