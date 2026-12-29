from typing import Literal

from fastapi import FastAPI,Request,Depends,HTTPException
from pydantic import BaseModel,ConfigDict,Field
from contextlib import asynccontextmanager
from  qdrant_client import QdrantClient
from google.genai import errors
from vector_store import (BASE,DOCUMENTS,initialize_store,search_documents)
from generation import generate_answer


@asynccontextmanager
async def lifespan(app:FastAPI):
    print("Initializing Qdrant....")
    client  = QdrantClient(path=str(BASE /".qdrant"))

    try:
        ids= initialize_store(client)
        if not ids :
            raise RuntimeError("No documents indexed")

        app.state.qdrant = client
        app.state.chunk_ids = ids

        print(f"Indexed chunks: {len(ids)}")

        yield

    finally:
        client.close()
        print("Qdrant connection closed")


app = FastAPI(
    title = "DocMind Ai",
    description="Ai-powered document question answering API",
    version="1.0.0",
    lifespan = lifespan
)

class QuestionRequest(BaseModel):

    model_config=ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    question :str = Field(
        min_length=3,
        max_length=1000
    )

    scope : Literal["employee","contractor","all"] = "all"


def get_store(request:Request):

    return {
        "client":request.app.state.qdrant,
        "ids":request.app.state.chunk_ids
    }
@app.get("/health")
def health_check():
    return {
        "status":"ok",
        "service":"DocMind AI"
    }

@app.post("/ask")
def ask_question(request:QuestionRequest,store:dict = Depends(get_store)):
    selected=(
        list(DOCUMENTS)
        if request.scope =="all"
        else [request.scope]
    )

    try:
        results  =  search_documents(
            store["client"],
            request.question,
            store["ids"],
            selected,k=3
        )
        if not results:
            return {
                "answer":"No relevant evidence found",
                "sources":[]
            }
        response = generate_answer(request.question,results)

        return response

    except errors.ServerError as error:
        raise HTTPException(
            status_code=503,
            detail="Ai server temporarily unavailable."
        ) from error