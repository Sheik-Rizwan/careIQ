"""
Voice router -- Whisper API proxy endpoint.
"""
import logging

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from typing import Optional

from app.middleware.auth import require_caregiver
from app.ai.voice import transcribe_audio

logger = logging.getLogger("careiq.voice_router")

router = APIRouter(prefix="/voice")


@router.post("/transcribe")
async def transcribe(
    audio: UploadFile = File(...),
    language: Optional[str] = Form(None),
    current_user: dict = Depends(require_caregiver),
):
    """Transcribe audio using Whisper API.
    
    Accepts: WAV, WebM, MP3, M4A, OGG, FLAC
    Max size: 10MB
    """
    # Validate content type
    allowed_types = {
        "audio/wav", "audio/wave", "audio/x-wav",
        "audio/webm", "audio/mp3", "audio/mpeg",
        "audio/m4a", "audio/mp4", "audio/ogg",
        "audio/flac", "application/octet-stream",
    }
    if audio.content_type and audio.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio type: {audio.content_type}",
        )

    try:
        audio_data = await audio.read()
        result = await transcribe_audio(
            audio_data=audio_data,
            filename=audio.filename or "recording.wav",
            language=language,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(status_code=500, detail="Transcription failed")

    return {
        "text": result["text"],
        "language": result["language"],
        "duration": result["duration"],
    }
