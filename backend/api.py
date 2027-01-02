from secrets import compare_digest
from datetime import datetime, timezone

import os

from pymongo.errors import PyMongoError
from pymongo.database import Database
from database import create_mongo_client, get_database
from fastapi import FastAPI,Request,Depends,HTTPException,UploadFile,File
from pydantic import BaseModel,ConfigDict,Field
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from google.genai import errors
from atlas_store import search_documents
from document_service import process_document
from generation import generate_answer


@asynccontextmanager
async def lifespan(app:FastAPI):
    if os.getenv("RENDER") and not os.getenv("DOCMIND_ACCESS_KEY"):
        raise RuntimeError("DOCMIND_ACCESS_KEY is required on Render")
    with create_mongo_client() as mongo_client:
        app.state.db = mongo_client[os.environ["MONGODB_DB"]]
        yield


app = FastAPI(
    title = "DocMind Ai",
    description="Ai-powered document question answering API",
    version="1.0.0",
    lifespan = lifespan
)

@app.middleware("http")
async def require_access(request: Request, call_next):
    key = os.getenv("DOCMIND_ACCESS_KEY")
    if key and request.url.path not in {"/health", "/ready"}:
        token = request.headers.get("authorization", "")
        if not compare_digest(token.encode(), f"Bearer {key}".encode()):
            return JSONResponse({"detail": "Invalid access key"}, status_code=401)
    return await call_next(request)


origin = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
if origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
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
def upload_document(
    file:UploadFile= File(...),
    db:Database =Depends(get_database),
):
    try:
        return process_document(
            file,db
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
            db,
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
