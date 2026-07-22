import json
import os
import subprocess
from pathlib import Path


SUPPORTED_FORMATS = {
    ".mp3",
    ".wav",
    ".m4a",
    ".mp4",
    ".webm",
    ".flac",
    ".ogg",
    ".aac",
}


def run_ffprobe(file_path: str) -> dict:
    """
    Dùng ffprobe để đọc thông tin kỹ thuật của file audio.
    """

    command = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        file_path,
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
    )

    return json.loads(result.stdout)


def extract_audio_metadata(file_path: str) -> dict:
    """
    Lấy metadata cơ bản của audio:
    - duration
    - sample_rate
    - channels
    - codec
    - file size
    """

    path = Path(file_path)

    if not path.exists():
        return {
            "is_readable": False,
            "error": "file_not_found",
        }

    file_extension = path.suffix.lower()
    file_size = os.path.getsize(file_path)

    try:
        probe_data = run_ffprobe(file_path)
    except FileNotFoundError:
        return {
            "is_readable": False,
            "error": "ffprobe_not_found",
        }
    except subprocess.CalledProcessError as error:
        return {
            "is_readable": False,
            "error": "ffprobe_failed",
            "detail": error.stderr,
        }
    except Exception as error:
        return {
            "is_readable": False,
            "error": "unknown_probe_error",
            "detail": str(error),
        }

    audio_stream = None

    for stream in probe_data.get("streams", []):
        if stream.get("codec_type") == "audio":
            audio_stream = stream
            break

    if not audio_stream:
        return {
            "is_readable": False,
            "error": "no_audio_stream",
        }

    duration = None

    if audio_stream.get("duration"):
        duration = float(audio_stream["duration"])
    elif probe_data.get("format", {}).get("duration"):
        duration = float(probe_data["format"]["duration"])

    sample_rate = None
    if audio_stream.get("sample_rate"):
        sample_rate = int(audio_stream["sample_rate"])

    channels = None
    if audio_stream.get("channels"):
        channels = int(audio_stream["channels"])

    codec_name = audio_stream.get("codec_name")

    bit_rate = None
    if audio_stream.get("bit_rate"):
        bit_rate = int(audio_stream["bit_rate"])
    elif probe_data.get("format", {}).get("bit_rate"):
        bit_rate = int(probe_data["format"]["bit_rate"])

    return {
        "is_readable": True,
        "file_extension": file_extension,
        "file_size": file_size,
        "file_size_mb": round(file_size / (1024 * 1024), 2),
        "duration_sec": round(duration, 2) if duration else None,
        "sample_rate": sample_rate,
        "channels": channels,
        "codec_name": codec_name,
        "bit_rate": bit_rate,
    }


def calculate_audio_quality(metadata: dict) -> dict:
    """
    Tính điểm chất lượng audio theo thang 100.

    Đây là bản MVP.
    Bản này chưa kiểm tra nhiễu, giọng nói, SNR.
    Trước mắt kiểm tra bằng metadata kỹ thuật.
    """

    if not metadata.get("is_readable"):
        return {
            "score": 0,
            "level": "poor",
            "decision": "manual_review",
            "reasons": [metadata.get("error", "unreadable_audio")],
        }

    score = 100
    reasons = []

    file_extension = metadata.get("file_extension")
    duration_sec = metadata.get("duration_sec")
    sample_rate = metadata.get("sample_rate")
    channels = metadata.get("channels")
    file_size_mb = metadata.get("file_size_mb")

    if file_extension not in SUPPORTED_FORMATS:
        score -= 30
        reasons.append("unsupported_format")

    if duration_sec is None:
        score -= 40
        reasons.append("missing_duration")
    elif duration_sec < 5:
        score -= 50
        reasons.append("too_short")
    elif duration_sec < 30:
        score -= 15
        reasons.append("short_audio")
    elif duration_sec > 3600:
        score -= 10
        reasons.append("very_long_audio")

    if sample_rate is None:
        score -= 20
        reasons.append("missing_sample_rate")
    elif sample_rate < 8000:
        score -= 40
        reasons.append("very_low_sample_rate")
    elif sample_rate < 16000:
        score -= 15
        reasons.append("low_sample_rate")

    if channels is None:
        score -= 10
        reasons.append("missing_channels")
    elif channels > 2:
        score -= 10
        reasons.append("too_many_channels")

    if file_size_mb is None:
        score -= 10
        reasons.append("missing_file_size")
    elif file_size_mb < 0.01:
        score -= 40
        reasons.append("file_too_small")
    elif file_size_mb > 200:
        score -= 20
        reasons.append("file_too_large")

    score = max(0, min(100, score))

    if score >= 85:
        level = "very_good"
        decision = "ready_for_transcription"
    elif score >= 70:
        level = "good"
        decision = "ready_for_transcription"
    elif score >= 50:
        level = "medium"
        decision = "manual_review"
    else:
        level = "poor"
        decision = "manual_review"

    return {
        "score": score,
        "level": level,
        "decision": decision,
        "reasons": reasons,
    }


def analyze_audio_quality(file_path: str) -> dict:
    """
    Hàm chính sẽ được Celery gọi.
    """

    metadata = extract_audio_metadata(file_path)
    quality = calculate_audio_quality(metadata)

    return {
        "metadata": metadata,
        "quality": quality,
    }