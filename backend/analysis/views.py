from bson import ObjectId
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.db import get_mongo_db


def serialize_analysis(document):
    return {
        "id": str(document["_id"]),
        "interaction_id": document.get("interaction_id"),
        "transcript_id": document.get("transcript_id"),
        "candidate_id": document.get("candidate_id"),
        "campaign_id": document.get("campaign_id"),

        "analysis_type": document.get("analysis_type"),
        "summary": document.get("summary"),
        "candidate_interest": document.get("candidate_interest"),
        "availability": document.get("availability"),
        "mentioned_documents": document.get("mentioned_documents", []),
        "locations": document.get("locations", []),
        "next_action": document.get("next_action"),
        "suitability_score": document.get("suitability_score"),
        "rule_version": document.get("rule_version"),
        "matched_rules": document.get("matched_rules", {}),
        "segment_count": document.get("segment_count"),

        "created_at": document.get("created_at").isoformat() if document.get("created_at") else None,
        "updated_at": document.get("updated_at").isoformat() if document.get("updated_at") else None,
    }


@api_view(["GET"])
def get_analysis_detail(request, analysis_id):
    db = get_mongo_db()

    try:
        object_id = ObjectId(analysis_id)
    except Exception:
        return Response(
            {"error": "Invalid analysis_id"},
            status=status.HTTP_400_BAD_REQUEST
        )

    document = db.transcript_analyses.find_one({"_id": object_id})

    if not document:
        return Response(
            {"error": "Analysis not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(serialize_analysis(document))


@api_view(["GET"])
def get_analysis_by_interaction(request, interaction_id):
    db = get_mongo_db()

    document = db.transcript_analyses.find_one({"interaction_id": interaction_id})

    if not document:
        return Response(
            {"error": "Analysis not found for this interaction"},
            status=status.HTTP_404_NOT_FOUND
        )

    return Response(serialize_analysis(document))