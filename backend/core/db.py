from django.conf import settings
from pymongo import MongoClient

_mongo_client = None


def get_mongo_db():
    global _mongo_client

    if _mongo_client is None:
        _mongo_client = MongoClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=2000
        )

    return _mongo_client[settings.MONGO_DB]