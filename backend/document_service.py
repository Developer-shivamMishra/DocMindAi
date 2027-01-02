from hashlib import sha256
from pathlib import Path
from  datetime import datetime,timezone
from threading import Lock

import pymupdf

from fastapi import  UploadFile,HTTPException
from pymongo.database import Database

from pdf_loader import load_pdf
from chunker import chunk_pages
from atlas_store import ingest
from guest_store import workspace

MAX_FILE_SIZE= 10*1024*1024

upload_lock = Lock()

def process_document(
        file:UploadFile,
        db:Database,
        owner: str,
)->dict:

    filename =  Path(file.filename or "").name

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=415,
            detail="Only PDF files are supported"
        )

    content = file.file.read(MAX_FILE_SIZE+1)

    if not content :
        raise HTTPException(
            status_code=400,
            detail="Empty file."
        )

    if len(content) >MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is  10MB"
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=415,
            detail="Invalid PDF file"
        )

    document_id = sha256(owner.encode() + b"\0" + content).hexdigest()

    with upload_lock:
        guest = workspace(owner)
        existing = guest.documents.get(document_id) if guest else db.documents.find_one({
            "_id":document_id, "owner": owner
        })
        if existing:
            return{
                "message":"Document already indexed",
                "document_id":document_id,
                "filename":existing["filename"],
                "chunks":existing["chunk_count"]
            }


        try:
            pages = load_pdf(filename, content)

        except (pymupdf.FileDataError, ValueError) as error:
            raise HTTPException(
                status_code=422,
                detail="Invalid or password-protected PDF."
            ) from error

        chunks = chunk_pages(pages)
        if len(chunks) > 50:
            raise HTTPException(413, "Please use a shorter PDF for the public demo (50 chunks maximum).")

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="No extractable text.OCR may be required"
            )

        document = {
            "owner": owner,
            "_id":document_id,
            "filename":filename,
            "page_count":len(pages),
            "chunk_count":len(chunks),
            "file_size":len(content),
            "created_at": datetime.now(timezone.utc)
        }

        if guest:
            workspace(owner, create=True).add(document, chunks)
        else:
            document["chunk_ids"] = ingest(db, document_id, chunks)
            db.documents.insert_one(document)

        return {
            "message": "Document indexed successfully",
            "document_id": document_id,
            "filename": filename,
            "pages": len(pages),
            "chunks": len(chunks)

        }
