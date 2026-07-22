import uuid
from typing import Any

from django.conf import settings
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
)
from sentence_transformers import SentenceTransformer


_embedding_model = None
_qdrant_client = None


def get_embedding_model():
    """
    Load model embedding một lần rồi tái sử dụng.
    Nếu load nhiều lần sẽ rất chậm và tốn RAM.
    """

    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)

    return _embedding_model


def get_qdrant_client():
    """
    Kết nối tới Qdrant đang chạy bằng Docker.
    """

    global _qdrant_client

    if _qdrant_client is None:
        _qdrant_client = QdrantClient(url=settings.QDRANT_URL)

    return _qdrant_client


def ensure_transcript_collection():
    """
    Tạo collection transcript_chunks nếu chưa tồn tại.
    Collection này dùng để lưu vector của transcript.
    """

    client = get_qdrant_client()
    collection_name = settings.QDRANT_TRANSCRIPT_COLLECTION

    existing_collections = client.get_collections().collections
    existing_names = [collection.name for collection in existing_collections]

    if collection_name not in existing_names:
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=settings.QDRANT_VECTOR_SIZE,
                distance=Distance.COSINE,
            ),
        )

    return collection_name


def build_transcript_chunks(
    interaction_id: str,
    transcript_id: str,
    segments: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Chuyển segments từ WhisperX thành chunks.

    Hiện tại:
    - mỗi segment = một chunk
    - mỗi chunk sẽ được lưu thành một vector trong Qdrant
    """

    chunks = []

    for index, segment in enumerate(segments):
        text = segment.get("text", "").strip()

        if not text:
            continue

        chunks.append(
            {
                "chunk_id": str(uuid.uuid4()),
                "interaction_id": interaction_id,
                "transcript_id": transcript_id,
                "chunk_index": index,
                "start": segment.get("start"),
                "end": segment.get("end"),
                "text": text,
            }
        )

    return chunks


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Biến danh sách text thành danh sách vector embedding.
    """

    model = get_embedding_model()

    vectors = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )

    return vectors.tolist()


def index_transcript_to_qdrant(
    interaction_id: str,
    transcript_id: str,
    segments: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Hàm chính để index transcript vào Qdrant.

    Nhận:
    - interaction_id
    - transcript_id
    - segments từ WhisperX

    Làm:
    - tạo chunks
    - tạo embedding cho từng chunk
    - lưu vào Qdrant
    """

    collection_name = ensure_transcript_collection()

    chunks = build_transcript_chunks(
        interaction_id=interaction_id,
        transcript_id=transcript_id,
        segments=segments,
    )

    if not chunks:
        return {
            "success": False,
            "collection_name": collection_name,
            "indexed_chunks": 0,
            "message": "No transcript chunks to index",
        }

    texts = [chunk["text"] for chunk in chunks]
    vectors = embed_texts(texts)

    points = []

    for chunk, vector in zip(chunks, vectors):
        points.append(
            PointStruct(
                id=chunk["chunk_id"],
                vector=vector,
                payload={
                    "interaction_id": chunk["interaction_id"],
                    "transcript_id": chunk["transcript_id"],
                    "chunk_index": chunk["chunk_index"],
                    "start": chunk["start"],
                    "end": chunk["end"],
                    "text": chunk["text"],
                },
            )
        )

    client = get_qdrant_client()

    client.upsert(
        collection_name=collection_name,
        points=points,
    )

    return {
        "success": True,
        "collection_name": collection_name,
        "indexed_chunks": len(points),
    }


def search_transcript_chunks(query: str, limit: int = 5) -> dict[str, Any]:
    """
    Search semantic trong Qdrant.

    Ví dụ query:
    'ứng viên cần chuẩn bị giấy tờ gì'

    Qdrant sẽ tìm các đoạn transcript gần nghĩa nhất.
    """

    collection_name = ensure_transcript_collection()

    query_vector = embed_texts([query])[0]

    client = get_qdrant_client()

    try:
        search_results = client.query_points(
            collection_name=collection_name,
            query=query_vector,
            limit=limit,
        ).points
    except AttributeError:
        search_results = client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=limit,
        )

    results = []

    for result in search_results:
        payload = result.payload or {}

        results.append(
            {
                "score": result.score,
                "interaction_id": payload.get("interaction_id"),
                "transcript_id": payload.get("transcript_id"),
                "chunk_index": payload.get("chunk_index"),
                "start": payload.get("start"),
                "end": payload.get("end"),
                "text": payload.get("text"),
            }
        )

    return {
        "query": query,
        "collection_name": collection_name,
        "results": results,
    }