from typing import Literal
from datetime import datetime, timezone

import os

from pymongo.errors import PyMongoError
from pymongo.database import Database
from database import create_mongo_client, get_database
from fastapi import FastAPI,Request,Depends,HTTPException,UploadFile,File
from pydantic import BaseModel,ConfigDict,Field
from contextlib import asynccontextmanager
from  qdrant_client import QdrantClient
from google.genai import errors
from vector_store import (BASE,ensure_collection,DOCUMENTS,initialize_store,search_documents)
from document_service import process_document
from generation import generate_answer


@asynccontextmanager
async def lifespan(app:FastAPI):
    print("Initializing Qdrant....")
    client  = QdrantClient(path=str(BASE /".qdrant"))
    mongo_client=None

    try:
        print("Connecting to database...")

        mongo_client = create_mongo_client()
        db_name=os.getenv("MONGODB_DB")

        if not db_name:
            raise RuntimeError("database is  missing")

        app.state.mongo_client =mongo_client
        app.state.db = mongo_client[db_name]
        print(f"MongoDb connected:{db_name}")

        ensure_collection(client)
        app.state.qdrant =client
        print("Qdrant collection ready")

        yield

    finally:
        if mongo_client is not None:
            mongo_client.close()
            print("MongoDb connection closed")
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

    document_id:str | None =Field(
        default=None,
        pattern=r"^[a-f0-9]{64}$"
    )


def get_store(request:Request)->QdrantClient:

    return request.app.state.qdrant


@app.get("/health")
def health_check():
    return {
        "status":"ok",
        "service":"DocMind AI"
    }

@app.get("/ready")
def readiness_check(
    db:Database = Depends(get_database)
):
    try:
        db.command("ping")
        return{
            "status":"ready",
            "mongodb":"connected"
        }
    except PyMongoError as error:
        raise HTTPException(
            status_code=503,
            detail="MongoDB is unavailable"
        )from error


@app.post("/upload")
def uploa_document(
    file:UploadFile= File(...),
    db:Database =Depends(get_database),
    client:QdrantClient = Depends(get_store)
):
    try:
        return process_document(
            file,db,client
        )
    except errors.ServerError as error:
        raise HTTPException(
            status_code=503,
            detail="Embedding service unavailable"
        )from error

    except PyMongoError as error:
        raise HTTPException(
            status_code=503,
            detail="Document database unavailable"
        )from error


@app.get("/documents")
def list_documents(db:Database = Depends(get_database)):
    documents = db.documents.find(
        {},{"chunk_ids": 0}).sort("created_at",-1)

    return {
        "documents": [
            {
                "document_id": doc["_id"],
                "filename": doc["filename"],
                "pages": doc["page_count"],
                "chunks": doc["chunk_count"],
                "file_size": doc["file_size"],
                "created_at": doc["created_at"]
            }
            for doc in documents
            ]
        }


@app.get("/messages")
def get_messages(db:Database = Depends(get_database)):

    conversations = db.messages.find({}).sort([
        ("created_at",1),
        ("_id",1)
    ])
    messages =[]

    for chat in conversations:

        messages.append({
            "id":str(chat["_id"]) + "-user",
            "role":"user",
            "content":chat["question"],
            "documentId":chat["document_id"]
        })

        messages.append({
            "id": str(chat["_id"]) + "-assistant",
            "role": "assistant",
            "content": chat["answer"],
            "sources": chat["sources"],
            "documentId": chat["document_id"]
        })

    return {"messages": messages}

def get_recent_history(db:Database,document_id:str | None,limit:int = 5) -> list[dict]:

    conversations = list(
        db.messages.find(
            {"document_id": document_id},
            {
                "_id": 0,
                "question": 1,
                "answer": 1
            }
        )
        .sort([("created_at", -1), ("_id", -1)])
        .limit(limit)
    )

    conversations.reverse()
    return conversations


@app.post("/ask")
def ask_question(
    request: QuestionRequest,
    db: Database = Depends(get_database),
    client: QdrantClient = Depends(get_store)
):
    query = {}

    if request.document_id:
        query["_id"] = request.document_id

    documents = list(
        db.documents.find(
            query,
            {"_id": 1, "chunk_ids": 1}
        )
    )

    if not documents:
        raise HTTPException(
            status_code=404,
            detail="No indexed documents found."
        )

    selected = [
        doc["_id"]
        for doc in documents
    ]

    ids = [
        chunk_id
        for doc in documents
        for chunk_id in doc["chunk_ids"]
    ]

    try:
        history = get_recent_history(db,request.document_id)

        search_query =request.question

        if history:
            previous_question = history[-1]["question"]

            search_query =(
                f"Previous question: {previous_question}\n"
                f"current question: {request.question}"
            )
        results  =  search_documents(
            client,
            search_query,
            ids,
            selected,k=3
        )
        if not results:
            response = {
                "answer": "I couldn't find relevant information in the document",
                "sources":[]
            }
        else:
            response = generate_answer(
                question = request.question,
                results = results,
                history = history
            )

        chat_record = {
            "document_id": request.document_id,
            "question": request.question,
            "answer": response["answer"],
            "sources": response["sources"],
            "created_at": datetime.now(timezone.utc)
        }

        db.messages.insert_one(chat_record)

        return response

    except errors.ServerError as error:
        raise HTTPException(
            status_code=503,
            detail="Ai server temporarily unavailable."
        ) from error

    except PyMongoError as error:
       raise HTTPException(
            status_code=503,
            detail="Unable to load or save chat history."
        ) from error
