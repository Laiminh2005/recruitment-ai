from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from embeddings.services import search_transcript_chunks


@api_view(["POST"])
def search_transcripts(request):
    """
    Search semantic transcript chunks bằng Qdrant.

    Body mẫu:
    {
        "query": "ứng viên cần chuẩn bị giấy tờ gì",
        "limit": 5
    }
    """

    query = request.data.get("query")
    limit = request.data.get("limit", 5)

    if not query:
        return Response(
            {
                "error": "query is required"
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        limit = int(limit)
    except Exception:
        return Response(
            {
                "error": "limit must be a number"
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    if limit <= 0:
        limit = 5

    if limit > 20:
        limit = 20

    try:
        search_result = search_transcript_chunks(
            query=query,
            limit=limit,
        )

        return Response(search_result)

    except Exception as error:
        return Response(
            {
                "error": "semantic_search_failed",
                "detail": str(error),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )