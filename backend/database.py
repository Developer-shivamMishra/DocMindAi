import os

from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.database import Database
from fastapi import  Request


load_dotenv(Path(__file__).with_name(".env"))

def create_mongo_client() -> MongoClient:
    url = os.getenv("MONGODB_URI")

    if not url:
        raise RuntimeError("database url is missing")

    client = MongoClient(
        url,
        serverSelectionTimeoutMS = 5000
    )

    try:
        client.admin.command("ping")

    except Exception:
        client.close()
        raise

    return client

def get_database(request:Request)->Database:
    return request.app.state.db