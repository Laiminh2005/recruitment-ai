import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from bson import ObjectId
from django.conf import settings
from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status

from core.db import get_mongo_db

from .tasks import process_uploaded_audio

ALLOWED_AUDIO_EXTENSIONS = {
    ".mp3",
    ".wav",
    ".m4a",
    ".mp4",
    ".webm",
    ".flac",
    ".ogg",
    ".aac",
}

MAX_AUDIO_SIZE_MB = 200


def serialize_interaction(document):
    return {
        "id": str(document["_id"]),
        "candidate_id": document.get("candidate_id"),
        "campaign_id": document.get("campaign_id"),
        "interaction_type": document.get("interaction_type"),
        "original_filename": document.get("original_filename"),
        "stored_filename": document.get("stored_filename"),
        "audio_file_path": document.get("audio_file_path"),
        "file_size": document.get("file_size"),
        "status": document.get("status"),
        "processing_status": document.get("processing_status"),
        "celery_task_id": document.get("celery_task_id"),

        "audio_quality_score": document.get("audio_quality_score"),
        "audio_quality_level": document.get("audio_quality_level"),
        "audio_quality_reasons": document.get("audio_quality_reasons"),
        "audio_metadata": document.get("audio_metadata"),

        "transcript_id": document.get("transcript_id"),
        "transcription_started_at": document.get("transcription_started_at").isoformat() if document.get("transcription_started_at") else None,
        "transcription_finished_at": document.get("transcription_finished_at").isoformat() if document.get("transcription_finished_at") else None,
        "transcription_error": document.get("transcription_error"),

        "created_at": document.get("created_at").isoformat() if document.get("created_at") else None,
        "updated_at": document.get("updated_at").isoformat() if document.get("updated_at") else None,
        "quality_check_started_at": document.get("quality_check_started_at").isoformat() if document.get("quality_check_started_at") else None,
        "quality_check_finished_at": document.get("quality_check_finished_at").isoformat() if document.get("quality_check_finished_at") else None,
    }


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def upload_audio(request):
    candidate_id = request.data.get("candidate_id")
    campaign_id = request.data.get("campaign_id")
    interaction_type = request.data.get("interaction_type", "interview")
    audio_file = request.FILES.get("audio_file")

    if not candidate_id:
        return Response(
            {"error": "candidate_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not campaign_id:
        return Response(
            {"error": "campaign_id is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not audio_file:
        return Response(
            {"error": "audio_file is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    original_filename = audio_file.name
    file_extension = Path(original_filename).suffix.lower()

    if file_extension not in ALLOWED_AUDIO_EXTENSIONS:
        return Response(
            {
                "error": "Unsupported audio format",
                "allowed_formats": sorted(ALLOWED_AUDIO_EXTENSIONS)
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    file_size_mb = audio_file.size / (1024 * 1024)

    if file_size_mb > MAX_AUDIO_SIZE_MB:
        return Response(
            {
                "error": f"Audio file is too large. Max size is {MAX_AUDIO_SIZE_MB} MB"
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    audio_dir = settings.MEDIA_ROOT / "audio"
    os.makedirs(audio_dir, exist_ok=True)

    stored_filename = f"{uuid.uuid4()}{file_extension}"
    stored_path = audio_dir / stored_filename

    with open(stored_path, "wb+") as destination:
        for chunk in audio_file.chunks():
            destination.write(chunk)

    relative_audio_path = f"media/audio/{stored_filename}"

    now = datetime.now(timezone.utc)

    interaction_document = {
        "candidate_id": candidate_id,
        "campaign_id": campaign_id,
        "interaction_type": interaction_type,

        "original_filename": original_filename,
        "stored_filename": stored_filename,
        "audio_file_path": relative_audio_path,
        "absolute_audio_path": str(stored_path),

        "file_extension": file_extension,
        "file_size": audio_file.size,
        "file_size_mb": round(file_size_mb, 2),

        "status": "uploaded",
        "processing_status": "uploaded",

        "audio_quality": None,
        "transcript_id": None,

        "created_at": now,
        "updated_at": now,
    }

    db = get_mongo_db()
    result = db.interactions.insert_one(interaction_document)

    interaction_document["_id"] = result.inserted_id

    celery_task = process_uploaded_audio.delay(str(result.inserted_id))

    db.interactions.update_one(
        {"_id": result.inserted_id},
        {
            "$set": {
                "processing_status": "queued",
                "celery_task_id": celery_task.id,
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )

    interaction_document["processing_status"] = "queued"
    interaction_document["celery_task_id"] = celery_task.id

    return Response(
        {
            "message": "Audio uploaded successfully",
            "interaction_id": str(result.inserted_id),
            "status": "uploaded",
            "processing_status": "queued",
            "celery_task_id": celery_task.id,
            "data": serialize_interaction(interaction_document),
        },
        status=status.HTTP_201_CREATED
    )


@api_view(["GET"])
def list_interactions(request):
    db = get_mongo_db()

    documents = db.interactions.find().sort("created_at", -1).limit(50)

    data = [serialize_interaction(document) for document in documents]

    return Response(
        {
            "count": len(data),
            "results": data,
        }
    )


@api_view(["GET"])
def get_interaction_detail(request, interaction_id):
    db = get_mongo_db()

    try:
        object_id = ObjectId(interaction_id)
    except Exception:
        return Response(
            {"error": "Invalid interaction_id"},
            status=status.HTTP_400_BAD_REQUEST
        )

    document = db.interactions.find_one({"_id": object_id})

    if not document:
        return Response(
            {"error": "Interaction not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(serialize_interaction(document))


@api_view(["GET"])
def get_interaction_status(request, interaction_id):
    db = get_mongo_db()

    try:
        object_id = ObjectId(interaction_id)
    except Exception:
        return Response(
            {"error": "Invalid interaction_id"},
            status=status.HTTP_400_BAD_REQUEST
        )

    document = db.interactions.find_one(
        {"_id": object_id},
        {
            "status": 1,
            "processing_status": 1,
            "celery_task_id": 1,

            "audio_quality_score": 1,
            "audio_quality_level": 1,
            "audio_quality_reasons": 1,
            "audio_metadata": 1,

            "transcript_id": 1,
            "transcription_started_at": 1,
            "transcription_finished_at": 1,
            "transcription_error": 1,

            "quality_check_started_at": 1,
            "quality_check_finished_at": 1,
            "created_at": 1,
            "updated_at": 1,

            "analysis_id": 1,
            "analysis_summary": 1,
            "analysis_candidate_interest": 1,
            "analysis_availability": 1,
            "analysis_next_action": 1,
            "analysis_suitability_score": 1,
            "analysis_started_at": 1,
            "analysis_finished_at": 1,
            "analysis_error": 1,

            "qdrant_collection": 1,
            "qdrant_indexed_chunks": 1,
            "qdrant_error": 1,
            "qdrant_indexing_started_at": 1,
            "qdrant_indexing_finished_at": 1,
        }
    )

    if not document:
        return Response(
            {"error": "Interaction not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(
        {
            "interaction_id": str(document["_id"]),
            "status": document.get("status"),
            "processing_status": document.get("processing_status"),
            "celery_task_id": document.get("celery_task_id"),

            "audio_quality_score": document.get("audio_quality_score"),
            "audio_quality_level": document.get("audio_quality_level"),
            "audio_quality_reasons": document.get("audio_quality_reasons"),
            "audio_metadata": document.get("audio_metadata"),

            "transcript_id": document.get("transcript_id"),
            "transcription_started_at": document.get("transcription_started_at").isoformat() if document.get("transcription_started_at") else None,
            "transcription_finished_at": document.get("transcription_finished_at").isoformat() if document.get("transcription_finished_at") else None,
            "transcription_error": document.get("transcription_error"),

            "created_at": document.get("created_at").isoformat() if document.get("created_at") else None,
            "updated_at": document.get("updated_at").isoformat() if document.get("updated_at") else None,
            "quality_check_started_at": document.get("quality_check_started_at").isoformat() if document.get("quality_check_started_at") else None,
            "quality_check_finished_at": document.get("quality_check_finished_at").isoformat() if document.get("quality_check_finished_at") else None,

            "analysis_id": document.get("analysis_id"),
            "analysis_summary": document.get("analysis_summary"),
            "analysis_candidate_interest": document.get("analysis_candidate_interest"),
            "analysis_availability": document.get("analysis_availability"),
            "analysis_next_action": document.get("analysis_next_action"),
            "analysis_suitability_score": document.get("analysis_suitability_score"),
            "analysis_started_at": document.get("analysis_started_at").isoformat() if document.get("analysis_started_at") else None,
            "analysis_finished_at": document.get("analysis_finished_at").isoformat() if document.get("analysis_finished_at") else None,
            "analysis_error": document.get("analysis_error"),

            "qdrant_collection": document.get("qdrant_collection"),
            "qdrant_indexed_chunks": document.get("qdrant_indexed_chunks"),
            "qdrant_error": document.get("qdrant_error"),
            "qdrant_indexing_started_at": document.get("qdrant_indexing_started_at").isoformat() if document.get("qdrant_indexing_started_at") else None,
            "qdrant_indexing_finished_at": document.get("qdrant_indexing_finished_at").isoformat() if document.get("qdrant_indexing_finished_at") else None,
        }
    )