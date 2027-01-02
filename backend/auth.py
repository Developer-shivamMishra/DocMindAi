from datetime import datetime, timedelta, timezone
from hashlib import pbkdf2_hmac, sha256
from secrets import compare_digest, token_bytes, token_hex
from threading import Lock
from time import monotonic
import re

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from database import get_database

router = APIRouter(prefix="/auth")
_lock = Lock()
_windows = {}


def limit(bucket, maximum):
    # A per-process safety cap for the single Render worker.
    minute = int(monotonic() // 60)
    with _lock:
        if minute not in _windows:
            _windows.clear()
            _windows[minute] = {}
        counts = _windows[minute]
        if counts.get(bucket, 0) >= maximum:
            raise HTTPException(429, "Too many requests. Try again in a minute.")
        counts[bucket] = counts.get(bucket, 0) + 1


class Credentials(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_-]{3,32}$")
    password: str = Field(min_length=12, max_length=128)


def password_hash(password, salt):
    return pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def session_key(request):
    scheme, _, value = request.headers.get("authorization", "").partition(" ")
    if scheme not in ("Guest", "Bearer") or not re.fullmatch("[a-f0-9]{64}", value):
        raise HTTPException(401, "Session required")
    return scheme, sha256(value.encode()).hexdigest()


def owner_id(request: Request, db=Depends(get_database)):
    scheme, key = session_key(request)
    if scheme == "Guest":
        return "guest:" + key
    session = db.sessions.find_one({"_id": key, "expires": {"$gt": datetime.now(timezone.utc)}})
    if not session:
        raise HTTPException(401, "Session expired")
    return session["owner"]


def start_session(db, user):
    token = token_hex(32)
    db.sessions.insert_one({
        "_id": sha256(token.encode()).hexdigest(),
        "owner": user["owner"],
        "expires": datetime.now(timezone.utc) + timedelta(days=7),
    })
    return {"token": token, "username": user["_id"]}


@router.post("/register")
def register(credentials: Credentials, db=Depends(get_database)):
    limit("register", 15)
    salt = token_bytes(16)
    user = {
        "_id": credentials.username.lower(),
        "owner": "account:" + token_hex(24),
        "salt": salt,
        "password_hash": password_hash(credentials.password, salt),
    }
    try:
        db.users.insert_one(user)
    except DuplicateKeyError:
        raise HTTPException(409, "That username is taken.")
    return start_session(db, user)


@router.post("/login")
def login(credentials: Credentials, db=Depends(get_database)):
    name = credentials.username.lower()
    limit("login", 60)
    limit(("login", name), 8)
    user = db.users.find_one({"_id": name})
    actual = password_hash(credentials.password, user["salt"] if user else bytes(16))
    if not user or not compare_digest(actual, user["password_hash"]):
        raise HTTPException(401, "Incorrect username or password.")
    return start_session(db, user)


@router.post("/logout")
def logout(request: Request, db=Depends(get_database)):
    scheme, key = session_key(request)
    if scheme == "Bearer":
        db.sessions.delete_one({"_id": key})
    return {"ok": True}
