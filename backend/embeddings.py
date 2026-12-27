import os
from  pathlib import Path

from dotenv import load_dotenv
from google  import genai
from google.genai import types


load_dotenv(Path(__file__).with_name(".env"))

def embed_document(text:str) -> list[float]:

    if not text.strip():
        raise ValueError("Cannot embed empty text")

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise  RuntimeError("Set api_key")

    with genai.Client(api_key = api_key) as client:

        result = client.models.embed_content(
            model="gemini-embedding-2",
            contents=f"title: none | text: {text}",
            config=types.EmbedContentConfig(
                output_dimensionality=768
            )
        )

    if not result.embeddings or  not  result.embeddings[0].values:
        raise ValueError("Gemini returend no vecotr")

    return result.embeddings[0].values