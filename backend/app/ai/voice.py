"""
Voice transcription -- Whisper API client.
"""
import logging
import io
from typing import Optional

from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger("careiq.voice")
settings = get_settings()


async def transcribe_audio(
    audio_data: bytes,
    filename: str = "recording.wav",
    language: Optional[str] = None,
) -> dict:
    """Transcribe audio using OpenAI Whisper API.
    
    Args:
        audio_data: Raw audio bytes (WAV or WebM)
        filename: Original filename for format detection
        language: Optional ISO 639-1 language code
    
    Returns:
        {text: str, language: str, duration: float}
    """
    if not settings.openai_api_key:
        logger.warning("OpenAI API key not set. Returning empty transcript.")
        return {"text": "", "language": "en", "duration": 0.0}

    # Validate file size (max 10MB)
    if len(audio_data) > 10 * 1024 * 1024:
        raise ValueError("Audio file too large. Maximum size is 10MB.")

    # Validate file type
    valid_extensions = {".wav", ".webm", ".mp3", ".m4a", ".ogg", ".flac"}
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ".wav"
    if ext not in valid_extensions:
        raise ValueError(f"Unsupported audio format: {ext}. Supported: {', '.join(valid_extensions)}")

    client = OpenAI(api_key=settings.openai_api_key)

    audio_file = io.BytesIO(audio_data)
    audio_file.name = filename

    kwargs = {
        "model": settings.openai_whisper_model,
        "file": audio_file,
        "response_format": "verbose_json",
    }
    if language:
        kwargs["language"] = language

    response = client.audio.transcriptions.create(**kwargs)

    return {
        "text": response.text,
        "language": getattr(response, "language", "en"),
        "duration": getattr(response, "duration", 0.0),
    }
