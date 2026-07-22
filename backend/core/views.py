from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
from pymongo import MongoClient
from qdrant_client import QdrantClient
import redis


@api_view(["GET"])
def health_check(request):
    services = {
        "django": "ok",
        "mongodb": "unknown",
        "qdrant": "unknown",
        "redis": "unknown",
    }
    
    errors = {}

    # Check MongoDB
    try:
        mongo_client = MongoClient(
            settings.MONGO_URI,
            serverSelectionTimeoutMS=2000
        )
        mongo_client.admin.command("ping")
        services["mongodb"] = "ok"
    except Exception as error:
        services["mongodb"] = "error"
        errors["mongodb"] = str(error)

    # Check Qdrant
    try:
        qdrant_client = QdrantClient(
            url=settings.QDRANT_URL,
            timeout=2
        )
        qdrant_client.get_collections()
        services["qdrant"] = "ok"
    except Exception as error:
        services["qdrant"] = "error"
        errors["qdrant"] = str(error)

    # Check Redis
    try:
        redis_client = redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=2,
            socket_timeout=2
        )
        redis_client.ping()
        services["redis"] = "ok"
    except Exception as error:
        services["redis"] = "error"
        errors["redis"] = str(error)

    status = "ok" if all(value == "ok" for value in services.values()) else "error"

    response_data = {
        "status": status,
        "services": services,
    }

    if errors:
        response_data["errors"] = errors

    return Response(response_data)