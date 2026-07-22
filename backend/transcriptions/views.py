from bson import ObjectId
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.db import get_mongo_db


def serialize_transcript(document):
    return {
        "id": str(document["_id"]),
        "interaction_id": document.get("interaction_id"),
        "candidate_id": document.get("candidate_id"),
        "campaign_id": document.get("campaign_id"),
        "engine": document.get("engine"),
        "model_name": document.get("model_name"),
        "language": document.get("language"),
        "full_text": document.get("full_text"),
        "segments": document.get("segments", []),
        "whisperx_json_path": document.get("whisperx_json_path"),
        "output_dir": document.get("output_dir"),
        "created_at": document.get("created_at").isoformat() if document.get("created_at") else None,
        "updated_at": document.get("updated_at").isoformat() if document.get("updated_at") else None,
    }


@api_view(["GET"])
def get_transcript_detail(request, transcript_id):
    db = get_mongo_db()

    try:
        object_id = ObjectId(transcript_id)
    except Exception:
        return Response(
            {"error": "Invalid transcript_id"},
            status=status.HTTP_400_BAD_REQUEST
        )

    document = db.transcripts.find_one({"_id": object_id})

    if not document:
        return Response(
            {"error": "Transcript not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(serialize_transcript(document))


@api_view(["GET"])
def get_transcript_by_interaction(request, interaction_id):
    db = get_mongo_db()

    document = db.transcripts.find_one({"interaction_id": interaction_id})

    if not document:
        return Response(
            {"error": "Transcript not found for this interaction"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(serialize_transcript(document))