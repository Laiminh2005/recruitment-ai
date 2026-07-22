import json
import os
import subprocess
import sys
from pathlib import Path


def get_whisperx_executable() -> str:
    """
    Lấy đường dẫn whisperx.exe trong môi trường ảo .venv.
    Dùng cách này để Celery gọi đúng WhisperX của project.
    """

    scripts_dir = Path(sys.executable).parent

    if os.name == "nt":
        whisperx_path = scripts_dir / "whisperx.exe"
    else:
        whisperx_path = scripts_dir / "whisperx"

    if whisperx_path.exists():
        return str(whisperx_path)

    return "whisperx"


def find_json_result(output_dir: Path, audio_path: str) -> Path:
    """
    Tìm file .json mà WhisperX tạo ra.
    Thường tên file sẽ giống tên audio.
    """

    audio_stem = Path(audio_path).stem
    expected_json = output_dir / f"{audio_stem}.json"

    if expected_json.exists():
        return expected_json

    json_files = list(output_dir.glob("*.json"))

    if not json_files:
        raise FileNotFoundError("WhisperX did not create any JSON result file")

    json_files.sort(key=lambda file: file.stat().st_mtime, reverse=True)

    return json_files[0]


def build_full_text(segments: list) -> str:
    """
    Ghép toàn bộ text từ các segment thành một đoạn transcript đầy đủ.
    """

    texts = []

    for segment in segments:
        text = segment.get("text", "").strip()

        if text:
            texts.append(text)

    return " ".join(texts).strip()


def run_whisperx_transcription(
    audio_path: str,
    output_root: str,
    model_name: str = "small",
    language: str = "vi",
    device: str = "cpu",
    compute_type: str = "int8",
) -> dict:
    """
    Chạy WhisperX bằng command line.
    Sau đó đọc file JSON kết quả và trả transcript về cho Celery.
    """

    audio_file = Path(audio_path)

    if not audio_file.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    output_dir = Path(output_root)
    output_dir.mkdir(parents=True, exist_ok=True)

    whisperx_executable = get_whisperx_executable()

    command = [
        whisperx_executable,
        str(audio_file),
        "--model",
        model_name,
        "--language",
        language,
        "--device",
        device,
        "--compute_type",
        compute_type,
        "--output_dir",
        str(output_dir),
    ]

    stdout_log_path = output_dir / "whisperx_stdout.log"
    stderr_log_path = output_dir / "whisperx_stderr.log"

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            check=True,
        )

        stdout_log_path.write_text(result.stdout or "", encoding="utf-8")
        stderr_log_path.write_text(result.stderr or "", encoding="utf-8")

    except subprocess.CalledProcessError as error:
        stdout_text = error.stdout or ""
        stderr_text = error.stderr or ""

        stdout_log_path.write_text(stdout_text, encoding="utf-8", errors="replace")
        stderr_log_path.write_text(stderr_text, encoding="utf-8", errors="replace")

        error_detail = {
            "message": "WhisperX command failed",
            "returncode": error.returncode,
            "command": command,
            "stdout_log_path": str(stdout_log_path),
            "stderr_log_path": str(stderr_log_path),
            "stdout_tail": stdout_text[-3000:],
            "stderr_tail": stderr_text[-3000:],
        }

        raise RuntimeError(json.dumps(error_detail, ensure_ascii=False, indent=2))

    json_path = find_json_result(output_dir, audio_path)

    with open(json_path, "r", encoding="utf-8") as file:
        whisperx_json = json.load(file)

    segments = whisperx_json.get("segments", [])
    full_text = build_full_text(segments)

    return {
        "full_text": full_text,
        "segments": segments,
        "language": whisperx_json.get("language", language),
        "whisperx_json_path": str(json_path),
        "output_dir": str(output_dir),
        "stdout_log_path": str(stdout_log_path),
        "stderr_log_path": str(stderr_log_path),
    }