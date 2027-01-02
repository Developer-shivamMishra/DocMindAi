import asyncio
from auth import router, owner_id, limit
from guest_store import cleanup_guests, workspace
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
from fastapi.exceptions import RequestValidationError
from google.genai import errors
from atlas_store import search_documents
from document_service import process_document
from generation import generate_answer


@asynccontextmanager
async def lifespan(app:FastAPI):
    with create_mongo_client() as mongo_client:
        app.state.db = mongo_client[os.environ["MONGODB_DB"]]
        async with asyncio.TaskGroup() as tasks:
            cleanup = tasks.create_task(cleanup_guests())
            try:
                yield
            finally:
                cleanup.cancel()


app = FastAPI(
    title = "DocMind Ai",
    description="Ai-powered document question answering API",
    version="1.0.0",
    lifespan = lifespan
)

app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/auth/"):
        return JSONResponse({"detail": "Check your username and password length."}, status_code=422)
    from fastapi.exception_handlers import request_validation_exception_handler
    return await request_validation_exception_handler(request, exc)


@app.middleware("http")
async def private_responses(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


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
    owner: str = Depends(owner_id),
):
    limit("uploads", 15)
    limit(("upload", owner), 5)
    try:
        return process_document(
            file, db, owner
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
def list_documents(db:Database = Depends(get_database), owner: str = Depends(owner_id)):
    guest = workspace(owner)
    if guest:
        documents = list(guest.documents.values())[::-1]
    else:
        documents = db.documents.find(
            {"owner": owner},{"chunk_ids": 0}).sort("created_at",-1)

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
def get_messages(db:Database = Depends(get_database), owner: str = Depends(owner_id)):
    if owner.startswith("guest:"):
        return {"messages": []}

    conversations = db.messages.find({"owner": owner}).sort([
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

def get_recent_history(db:Database,document_id:str | None,owner:str,limit:int = 5) -> list[dict]:

    conversations = list(
        db.messages.find(
            {"document_id": document_id, "owner": owner},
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
    owner: str = Depends(owner_id),
):
    limit("questions", 60)
    limit(("ask", owner), 15)
    query = {"owner": owner}

    if request.document_id:
        query["_id"] = request.document_id

    guest = workspace(owner)
    if guest:
        documents = [doc for doc in list(guest.documents.values())
                     if not request.document_id or doc["_id"] == request.document_id]
        if not documents:
            raise HTTPException(404, "Guest document unavailable. Please upload it again.")
    else:
        documents = list(db.documents.find(query, {"_id": 1, "chunk_ids": 1}))

    if not documents:
        raise HTTPException(
            status_code=404,
            detail="No indexed documents found."
        )

    selected = [
        doc["_id"]
        for doc in documents
    ]

    try:
        if guest:
            history = [
                {"question": q, "answer": a} for scope, q, a in list(guest.history)
                if scope == request.document_id
            ][-5:]
        else:
            history = get_recent_history(db,request.document_id,owner)

        search_query =request.question

        if history:
            previous_question = history[-1]["question"]

            search_query =(
                f"Previous question: {previous_question}\n"
                f"current question: {request.question}"
            )
        if guest:
            results = guest.search(search_query, selected)
        else:
            ids = [chunk_id for doc in documents for chunk_id in doc["chunk_ids"]]
            results = search_documents(db, search_query, ids, selected, k=3)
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

        if guest:
            guest.history.append((request.document_id, request.question, response["answer"]))
            return response

        chat_record = {
            "owner": owner,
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
