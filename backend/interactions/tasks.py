from datetime import datetime, timezone

from bson import ObjectId
from celery import shared_task
from django.conf import settings

from core.db import get_mongo_db
from audio_quality.services import analyze_audio_quality
from transcriptions.services import run_whisperx_transcription
from analysis.services import analyze_transcript_rules
from embeddings.services import index_transcript_to_qdrant

@shared_task(bind=True)
def process_uploaded_audio(self, interaction_id):
    """
    Giai đoạn 6A:
    Upload audio
    -> Audio Quality Check
    -> Nếu audio đạt thì chạy WhisperX
    -> Lưu transcript vào MongoDB
    -> Phân tích transcript bằng keyword/rule
    -> Lưu analysis vào MongoDB
    """

    db = get_mongo_db()

    # ==============================
    # 1. Kiểm tra interaction_id
    # ==============================
    try:
        object_id = ObjectId(interaction_id)
    except Exception:
        return {
            "success": False,
            "error": "Invalid interaction_id",
            "interaction_id": interaction_id,
        }

    interaction = db.interactions.find_one({"_id": object_id})

    if not interaction:
        return {
            "success": False,
            "error": "Interaction not found",
            "interaction_id": interaction_id,
        }

    audio_path = interaction.get("absolute_audio_path")

    if not audio_path:
        now = datetime.now(timezone.utc)

        db.interactions.update_one(
            {"_id": object_id},
            {
                "$set": {
                    "processing_status": "manual_review",
                    "audio_quality_error": "missing_audio_path",
                    "updated_at": now,
                }
            },
        )

        return {
            "success": False,
            "error": "missing_audio_path",
            "interaction_id": interaction_id,
        }

    # ==============================
    # 2. Audio Quality Check
    # ==============================
    quality_started_at = datetime.now(timezone.utc)

    db.interactions.update_one(
        {"_id": object_id},
        {
            "$set": {
                "processing_status": "quality_checking",
                "celery_task_id": self.request.id,
                "quality_check_started_at": quality_started_at,
                "updated_at": quality_started_at,
            }
        },
    )

    analysis_result = analyze_audio_quality(audio_path)

    quality = analysis_result["quality"]
    metadata = analysis_result["metadata"]

    quality_finished_at = datetime.now(timezone.utc)

    db.interactions.update_one(
        {"_id": object_id},
        {
            "$set": {
                "audio_metadata": metadata,
                "audio_quality": quality,
                "audio_quality_score": quality["score"],
                "audio_quality_level": quality["level"],
                "audio_quality_reasons": quality["reasons"],
                "processing_status": quality["decision"],
                "quality_check_finished_at": quality_finished_at,
                "updated_at": quality_finished_at,
            }
        },
    )

    # Nếu audio chưa đủ tốt thì không chạy WhisperX
    if quality["decision"] != "ready_for_transcription":
        return {
            "success": True,
            "interaction_id": interaction_id,
            "audio_quality_score": quality["score"],
            "audio_quality_level": quality["level"],
            "decision": quality["decision"],
            "message": "Audio requires manual review before transcription",
        }

    # ==============================
    # 3. Chạy WhisperX transcription
    # ==============================
    transcription_started_at = datetime.now(timezone.utc)

    db.interactions.update_one(
        {"_id": object_id},
        {
            "$set": {
                "processing_status": "transcribing",
                "transcription_started_at": transcription_started_at,
                "updated_at": transcription_started_at,
            }
        },
    )

    try:
        output_root = settings.MEDIA_ROOT / "transcripts" / str(object_id)

        transcription_result = run_whisperx_transcription(
            audio_path=audio_path,
            output_root=str(output_root),
            model_name="medium",
            language="vi",
            device="cpu",
            compute_type="int8",
        )

        transcription_finished_at = datetime.now(timezone.utc)

        transcript_document = {
            "interaction_id": str(object_id),
            "candidate_id": interaction.get("candidate_id"),
            "campaign_id": interaction.get("campaign_id"),
            "source_audio_path": audio_path,

            "engine": "whisperx",
            "model_name": "medium",
            "language": transcription_result.get("language", "vi"),

            "full_text": transcription_result["full_text"],
            "segments": transcription_result["segments"],

            "whisperx_json_path": transcription_result["whisperx_json_path"],
            "output_dir": transcription_result["output_dir"],

            "created_at": transcription_finished_at,
            "updated_at": transcription_finished_at,
        }

        transcript_insert_result = db.transcripts.insert_one(transcript_document)
        transcript_id = str(transcript_insert_result.inserted_id)

        db.interactions.update_one(
            {"_id": object_id},
            {
                "$set": {
                    "processing_status": "transcribed",
                    "transcript_id": transcript_id,
                    "transcription_finished_at": transcription_finished_at,
                    "updated_at": transcription_finished_at,
                }
            },
        )

    except Exception as error:
        failed_at = datetime.now(timezone.utc)

        db.interactions.update_one(
            {"_id": object_id},
            {
                "$set": {
                    "processing_status": "transcription_failed",
                    "transcription_error": str(error),
                    "transcription_failed_at": failed_at,
                    "updated_at": failed_at,
                }
            },
        )

        return {
            "success": False,
            "interaction_id": interaction_id,
            "processing_status": "transcription_failed",
            "error": str(error),
        }

    # ==============================
    # 4. Rule-based transcript analysis
    # ==============================
    analysis_started_at = datetime.now(timezone.utc)

    db.interactions.update_one(
        {"_id": object_id},
        {
            "$set": {
                "processing_status": "analyzing",
                "analysis_started_at": analysis_started_at,
                "updated_at": analysis_started_at,
            }
        },
    )

    try:
        rule_analysis_result = analyze_transcript_rules(
            full_text=transcription_result["full_text"],
            segments=transcription_result["segments"],
        )

        analysis_finished_at = datetime.now(timezone.utc)

        analysis_document = {
            "interaction_id": str(object_id),
            "transcript_id": transcript_id,
            "candidate_id": interaction.get("candidate_id"),
            "campaign_id": interaction.get("campaign_id"),

            "analysis_type": "rule_based",

            "summary": rule_analysis_result["summary"],
            "candidate_interest": rule_analysis_result["candidate_interest"],
            "availability": rule_analysis_result["availability"],
            "mentioned_documents": rule_analysis_result["mentioned_documents"],
            "locations": rule_analysis_result["locations"],
            "next_action": rule_analysis_result["next_action"],
            "suitability_score": rule_analysis_result["suitability_score"],
            "rule_version": rule_analysis_result["rule_version"],
            "matched_rules": rule_analysis_result["matched_rules"],
            "segment_count": rule_analysis_result["segment_count"],

            "created_at": analysis_finished_at,
            "updated_at": analysis_finished_at,
        }

        analysis_insert_result = db.transcript_analyses.insert_one(analysis_document)
        analysis_id = str(analysis_insert_result.inserted_id)

        indexing_started_at = datetime.now(timezone.utc)

        db.interactions.update_one(
            {"_id": object_id},
            {
                "$set": {
                    "processing_status": "indexing",

                    "transcript_id": transcript_id,
                    "analysis_id": analysis_id,

                    "analysis_summary": rule_analysis_result["summary"],
                    "analysis_candidate_interest": rule_analysis_result["candidate_interest"],
                    "analysis_availability": rule_analysis_result["availability"],
                    "analysis_next_action": rule_analysis_result["next_action"],
                    "analysis_suitability_score": rule_analysis_result["suitability_score"],

                    "analysis_finished_at": analysis_finished_at,
                    "qdrant_indexing_started_at": indexing_started_at,
                    "updated_at": indexing_started_at,
                }
            },
        )

        index_result = index_transcript_to_qdrant(
            interaction_id=str(object_id),
            transcript_id=transcript_id,
            segments=transcription_result["segments"],
        )

        indexing_finished_at = datetime.now(timezone.utc)

        if not index_result.get("success"):
            db.interactions.update_one(
                {"_id": object_id},
                {
                    "$set": {
                        "processing_status": "indexing_failed",
                        "qdrant_collection": index_result.get("collection_name"),
                        "qdrant_indexed_chunks": index_result.get("indexed_chunks", 0),
                        "qdrant_error": index_result.get("message", "Qdrant indexing failed"),
                        "qdrant_indexing_finished_at": indexing_finished_at,
                        "updated_at": indexing_finished_at,
                    }
                },
            )

            return {
                "success": False,
                "interaction_id": interaction_id,
                "processing_status": "indexing_failed",
                "transcript_id": transcript_id,
                "analysis_id": analysis_id,
                "qdrant_result": index_result,
            }

        db.interactions.update_one(
            {"_id": object_id},
            {
                "$set": {
                    "processing_status": "indexed",

                    "transcript_id": transcript_id,
                    "analysis_id": analysis_id,

                    "qdrant_collection": index_result["collection_name"],
                    "qdrant_indexed_chunks": index_result["indexed_chunks"],
                    "qdrant_indexing_finished_at": indexing_finished_at,

                    "updated_at": indexing_finished_at,
                }
            },
        )

        return {
            "success": True,
            "interaction_id": interaction_id,
            "processing_status": "indexed",
            "transcript_id": transcript_id,
            "analysis_id": analysis_id,
            "summary": rule_analysis_result["summary"],
            "candidate_interest": rule_analysis_result["candidate_interest"],
            "availability": rule_analysis_result["availability"],
            "next_action": rule_analysis_result["next_action"],
            "suitability_score": rule_analysis_result["suitability_score"],
            "qdrant_collection": index_result["collection_name"],
            "qdrant_indexed_chunks": index_result["indexed_chunks"],
        }

    except Exception as error:
        failed_at = datetime.now(timezone.utc)

        db.interactions.update_one(
            {"_id": object_id},
            {
                "$set": {
                    "processing_status": "analysis_failed",
                    "analysis_error": str(error),
                    "analysis_failed_at": failed_at,
                    "updated_at": failed_at,
                }
            },
        )

        return {
            "success": False,
            "interaction_id": interaction_id,
            "processing_status": "analysis_failed",
            "transcript_id": transcript_id,
            "error": str(error),
        }