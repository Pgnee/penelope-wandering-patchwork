"""Local Whisper transcription service for the Penelope reading system.

Listens on http://127.0.0.1:8011, exposes POST /transcribe which accepts a
multipart/form-data field named `audio` (typically a WebM/Opus blob from the
browser MediaRecorder) and returns:

    {"text": "...", "language": "en", "duration_s": 1.42, "model": "..."}

Designed to be run inside the `trellis` conda env so torch / ffmpeg are
already wired up:

    conda activate trellis
    python tools/whisper_service.py            # base model, port 8011
    WHISPER_MODEL=small python tools/whisper_service.py
    WHISPER_PORT=9000 python tools/whisper_service.py

The browser shim at threejs/study.html (recognise() with apiBackend='whisper')
falls back to WebSpeech if this service is unreachable, so it's safe to leave
this off when developing reading flows.
"""
from __future__ import annotations

import io
import logging
import os
import sys
import tempfile
import time
from pathlib import Path

LOG = logging.getLogger("whisper_service")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

PORT = int(os.environ.get("WHISPER_PORT", "8011"))
MODEL_NAME = os.environ.get("WHISPER_MODEL", "base")
DEVICE = os.environ.get("WHISPER_DEVICE", "")  # "" → auto, else "cuda" / "cpu"
LANGUAGE = os.environ.get("WHISPER_LANG", "en") or None  # None → autodetect

try:
    from fastapi import FastAPI, File, HTTPException, UploadFile
    from fastapi.middleware.cors import CORSMiddleware
    import uvicorn
except ModuleNotFoundError as exc:
    print(
        f"missing dependency: {exc}\n"
        "Install with: pip install fastapi uvicorn python-multipart\n"
        "and make sure openai-whisper or faster-whisper is available.",
        file=sys.stderr,
    )
    sys.exit(2)


def _pick_device() -> str:
    if DEVICE:
        return DEVICE
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


# Try faster-whisper first (faster + lower VRAM), fall back to openai-whisper.
class WhisperBackend:
    name: str
    model_name: str

    def transcribe(self, audio_path: Path) -> dict:  # pragma: no cover - interface
        raise NotImplementedError


class FasterWhisperBackend(WhisperBackend):
    def __init__(self, model_name: str, device: str):
        from faster_whisper import WhisperModel

        compute_type = "float16" if device == "cuda" else "int8"
        LOG.info("loading faster-whisper %s on %s (%s)", model_name, device, compute_type)
        self.model = WhisperModel(model_name, device=device, compute_type=compute_type)
        self.name = "faster-whisper"
        self.model_name = model_name

    def transcribe(self, audio_path: Path) -> dict:
        segs, info = self.model.transcribe(
            str(audio_path),
            language=LANGUAGE,
            beam_size=1,
            vad_filter=True,
        )
        text = " ".join(s.text.strip() for s in segs).strip()
        return {
            "text": text,
            "language": info.language or LANGUAGE or "en",
            "duration_s": float(info.duration or 0.0),
        }


class OpenAIWhisperBackend(WhisperBackend):
    def __init__(self, model_name: str, device: str):
        import whisper

        LOG.info("loading openai-whisper %s on %s", model_name, device)
        self.model = whisper.load_model(model_name, device=device)
        self.name = "openai-whisper"
        self.model_name = model_name

    def transcribe(self, audio_path: Path) -> dict:
        result = self.model.transcribe(
            str(audio_path),
            language=LANGUAGE,
            fp16=False,
        )
        return {
            "text": (result.get("text") or "").strip(),
            "language": result.get("language") or LANGUAGE or "en",
            "duration_s": 0.0,
        }


def _load_backend(model_name: str) -> WhisperBackend:
    device = _pick_device()
    try:
        return FasterWhisperBackend(model_name, device)
    except ModuleNotFoundError:
        LOG.info("faster-whisper not available, using openai-whisper")
    except Exception as exc:
        LOG.warning("faster-whisper load failed (%s); falling back to openai-whisper", exc)
    return OpenAIWhisperBackend(model_name, device)


app = FastAPI(title="Penelope Whisper Service", version="0.1")

# Allow the local dev server (any port) and file:// pages to call us.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

BACKEND: WhisperBackend | None = None


@app.on_event("startup")
def _startup():
    global BACKEND
    BACKEND = _load_backend(MODEL_NAME)
    LOG.info("ready: %s (%s) on port %s", BACKEND.name, BACKEND.model_name, PORT)


@app.get("/healthz")
def healthz():
    if BACKEND is None:
        return {"ok": False, "loaded": False}
    return {"ok": True, "backend": BACKEND.name, "model": BACKEND.model_name}


@app.post("/transcribe")
async def transcribe(audio: UploadFile = File(...)):
    if BACKEND is None:
        raise HTTPException(status_code=503, detail="model not loaded yet")
    raw = await audio.read()
    if not raw:
        raise HTTPException(status_code=400, detail="empty audio payload")
    suffix = Path(audio.filename or "utt.webm").suffix or ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as fp:
        fp.write(raw)
        path = Path(fp.name)
    t0 = time.time()
    try:
        result = BACKEND.transcribe(path)
    except Exception as exc:  # noqa: BLE001
        LOG.exception("transcription failed")
        raise HTTPException(status_code=500, detail=f"transcription failed: {exc}") from exc
    finally:
        try:
            path.unlink()
        except OSError:
            pass
    result["model"] = BACKEND.model_name
    result["latency_ms"] = int((time.time() - t0) * 1000)
    LOG.info(
        "transcribed %d bytes -> %r (%dms)",
        len(raw),
        result["text"][:80],
        result["latency_ms"],
    )
    return result


def main() -> None:
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="info")


if __name__ == "__main__":
    main()
