from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import settings


client: MongoClient | None = None
database: Database | None = None


def connect_to_mongodb() -> None:
    global client, database

    client = MongoClient(
        settings.MONGODB_URI,
        serverSelectionTimeoutMS=5000,
    )

    # Verify the connection before continuing.
    client.admin.command("ping")

    database = client[settings.MONGODB_DATABASE]

    print(f"Connected to MongoDB: {settings.MONGODB_DATABASE}")


def close_mongodb_connection() -> None:
    global client, database

    if client is not None:
        client.close()

    client = None
    database = None

    print("MongoDB connection closed")


def get_database() -> Database:
    if database is None:
        raise RuntimeError("MongoDB is not connected")

    return database