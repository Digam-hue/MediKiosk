"""
Voice / Speech Router — ASR using Groq Whisper-large-v3-turbo
POST /api/v1/voice/transcribe  → accepts audio file → returns transcript text
"""

import io
import logging
import requests as http_requests
from fastapi import APIRouter, UploadFile, File, Depends, Form
from fastapi.responses import JSONResponse

from app.config import settings
from app import auth, models

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["Voice & ASR"])

def detect_audio_mime(audio_bytes: bytes) -> tuple[str, str]:
    """Detect audio format from magic bytes to ensure proper Whisper API decoding."""
    if audio_bytes.startswith(b"RIFF"):
        return "patient_voice.wav", "audio/wav"
    elif audio_bytes.startswith(b"\x1a\x45\xdf\xa3") or b"webm" in audio_bytes[:64].lower():
        return "patient_voice.webm", "audio/webm"
    elif audio_bytes.startswith(b"OggS"):
        return "patient_voice.ogg", "audio/ogg"
    elif audio_bytes.startswith(b"ID3") or audio_bytes.startswith(b"\xff\xfb"):
        return "patient_voice.mp3", "audio/mp3"
    elif b"ftyp" in audio_bytes[:16]:
        return "patient_voice.mp4", "audio/mp4"
    return "patient_voice.webm", "audio/webm"

MULTILINGUAL_CLINICAL_PROMPT = (
    "Hospital patient consultation. Common symptoms: "
    "గుండె నొప్పి, ఎడమ వైపు నొప్పి, కడుపు నొప్పి, దగ్గు, జ్వరం, మోషన్స్, గ్యాస్, వాంతులు, "
    "सीने में दर्द, बाईं तरफ दर्द, पेट दर्द, बुखार, खांसी, उल्टी, दस्त, चक्कर, "
    "chest pain on left side, severe abdominal pain, high fever, duration days, scale rating."
)

GROQ_ASR_MODELS = {
    "fast": "whisper-large-v3-turbo",     # Ultra-fast, lowest latency (<250ms)
    "medium": "whisper-large-v3-turbo",   # Balanced latency and high accuracy
    "accurate": "whisper-large-v3",       # Flagship Groq Whisper Large V3 for maximum medical accuracy
}

@router.post(
    "/transcribe",
    summary="Transcribe Audio using Groq Whisper ASR",
    description="Upload audio (WAV/WebM/MP3/MP4/OGG) and get back transcribed text. Uses Groq Whisper-large-v3 for maximum accuracy.",
    responses={
        200: {"description": "Transcription successful"},
        400: {"description": "No audio data or unsupported format"},
        503: {"description": "Groq ASR service unavailable"},
    }
)
async def transcribe_audio(
    audio: UploadFile = File(..., description="Audio file (WAV, WebM, MP3, MP4, OGG, FLAC)"),
    language: str | None = Form(default=None, description="Language code: en, hi, te, ta, etc. or None for auto-detect"),
    model_quality: str = Form(default="accurate", description="'fast' (whisper-large-v3-turbo) or 'accurate' (whisper-large-v3)"),
    prompt: str | None = Form(default=None, description="Optional context prompt for Whisper ASR"),
):
    """Transcribe audio using Groq Whisper. Captures exactly what the patient/doctor speaks."""
    if not settings.GROK_API_KEY:
        return JSONResponse(
            status_code=503,
            content={"transcript": "", "error": "Groq API key not configured"}
        )

    model_id = GROQ_ASR_MODELS.get(model_quality, "whisper-large-v3")

    audio_bytes = await audio.read()
    if not audio_bytes or len(audio_bytes) < 100:
        return JSONResponse(
            status_code=400,
            content={"transcript": "", "error": "Empty audio file received"}
        )

    # Detect exact container format from audio header bytes
    filename, content_type = detect_audio_mime(audio_bytes)

    candidate_models = [model_id, "whisper-large-v3", "whisper-large-v3-turbo"]
    candidate_models = list(dict.fromkeys(candidate_models))

    # Supported Whisper language codes (if auto/none/unsupported, omit language for automatic identification)
    supported_langs = {"en", "hi", "te", "ta", "mr", "bn", "gu", "kn", "ml", "pa", "ur", "es", "fr", "de"}
    whisper_lang = None
    if language and language.lower() not in {"auto", "all", "none", ""}:
        clean_lang = language.lower().split("-")[0]
        if clean_lang in supported_langs:
            whisper_lang = clean_lang

    last_error = None
    for current_model in candidate_models:
        try:
            files = {
                "file": (filename, io.BytesIO(audio_bytes), content_type),
            }
            data = {
                "model": current_model,
                "response_format": "json",
                "temperature": 0.0,
            }
            if whisper_lang:
                data["language"] = whisper_lang
            if prompt and prompt.strip():
                data["prompt"] = prompt.strip()

            response = http_requests.post(
                f"{settings.GROK_API_BASE}/audio/transcriptions",
                headers={"Authorization": f"Bearer {settings.GROK_API_KEY}"},
                files=files,
                data=data,
                timeout=25
            )

            if response.status_code == 200:
                result = response.json()
                transcript = result.get("text", "").strip()
                logger.info(f"ASR transcription successful: '{transcript[:60]}...' using {current_model} (lang={whisper_lang or 'auto'})")
                return {
                    "transcript": transcript,
                    "model_used": current_model,
                    "language": whisper_lang or "auto",
                    "duration_seconds": result.get("duration"),
                    "error": None
                }
            else:
                logger.warning(f"Groq ASR attempt with {current_model} returned {response.status_code}: {response.text[:120]}")
                last_error = f"Error {response.status_code}: {response.text[:200]}"
                continue

        except Exception as e:
            logger.warning(f"ASR attempt failed on {current_model}: {e}")
            last_error = str(e)
            continue

    logger.error(f"All ASR models failed. Last error: {last_error}")
    return JSONResponse(
        status_code=503,
        content={"transcript": "", "error": f"Transcription failed: {last_error}"}
    )


@router.get("/models", summary="List Available ASR/TTS Models")
def list_voice_models():
    """Return the list of available voice models."""
    return {
        "asr_models": [
            {
                "id": "whisper-large-v3-turbo",
                "quality": "fast",
                "description": "Groq-hosted Whisper Large V3 Turbo — fast, supports 99 languages including Hindi and Telugu",
                "use_case": "Patient questionnaire responses, real-time voice"
            },
            {
                "id": "whisper-large-v3",
                "quality": "accurate",
                "description": "Groq-hosted Whisper Large V3 — highest accuracy, best for medical terminology",
                "use_case": "Doctor prescription dictation where accuracy is critical"
            }
        ],
        "tts_models": [
            {
                "id": "edge-tts-neural",
                "languages": ["en", "te", "hi", "or", "ta", "mr", "bn"],
                "description": "Microsoft Edge Neural TTS — natural human quality Indian neural voices with SHA-256 audio caching",
                "use_case": "Read clinical intake questions aloud in native languages (Telugu, Hindi, Odia, English)"
            }
        ],
        "currently_used_for": {
            "patient_intake_bot_speech": "edge-tts-neural (Telugu, Hindi, Odia, English)",
            "patient_voice_response": "whisper-large-v3-turbo (ASR)",
            "doctor_prescription_dictation": "whisper-large-v3 (ASR, high accuracy)"
        }
    }


# ── In-Memory SHA-256 TTS Audio Cache ───────────────────────────────────────
import hashlib
from fastapi.responses import Response
from pydantic import BaseModel

TTS_VOICE_MAP = {
    "en": "en-IN-NeerjaNeural",
    "te": "te-IN-ShrutiNeural",     # High-clarity Telugu Neural Voice
    "hi": "hi-IN-SwaraNeural",      # High-clarity Hindi Neural Voice
    "or": "hi-IN-SwaraNeural",      # Fallback for Odia
    "ta": "ta-IN-PallaviNeural",    # Tamil
    "mr": "mr-IN-AarohiNeural",     # Marathi
    "bn": "bn-IN-TanishaaNeural"    # Bengali
}

_tts_audio_cache: dict[str, bytes] = {}

class TTSRequest(BaseModel):
    text: str
    language: str = "en"
    voice: str | None = None
    rate: str = "+0%"      # Natural conversational cadence (+0% optimal for clear Telugu vowel distinction)
    pitch: str = "+0Hz"

def _clean_text_for_tts(text: str, language: str = "en") -> str:
    """
    Advanced Multilingual & Telugu TTS Normalizer:
    1. Removes emojis, markdown symbols, and technical formatting.
    2. Expands common medical abbreviations into natural native speech.
    3. Normalizes number ranges and scales for smooth conversational prosody.
    4. Preserves Unicode vowel diacritics and native punctuation.
    """
    import re
    if not text:
        return ""

    # Remove markdown formatting & brackets
    cleaned = re.sub(r"[\*\_`#\[\]\(\)\{\}\<\>]", " ", text)
    
    # Remove UI icons / emojis
    cleaned = re.sub(r"[^\u0C00-\u0C7F\u0900-\u097F\u0B00-\u0B7F\u0020-\u007E\.,\?!:;'\-/\"]+", " ", cleaned)

    lang = language.lower() if language else "en"

    if lang == "te":
        # Telugu Medical & Number Conversational Normalization
        telugu_rules = [
            (r"\bBP\b", "బీపీ"),
            (r"\bSugar\b", "షుగర్"),
            (r"\bECG\b", "ఈసీజీ"),
            (r"\bOPD\b", "ఓపీడీ"),
            (r"\bAI\b", "ఏఐ"),
            (r"\bHPI\b", "హెచ్‌పీఐ"),
            (r"\b0\s*-\s*10\b", "సున్నా నుండి పది"),
            (r"\b0\s*నుండి\s*10\b", "సున్నా నుండి పది"),
            (r"\b1\s*-\s*2\b", "ఒకటి నుండి రెండు"),
            (r"\b2\s*-\s*3\b", "రెండు నుండి మూడు"),
            (r"\b3\s*-\s*5\b", "మూడు నుండి ఐదు"),
            (r"\bmg\b", "మిల్లీగ్రాములు"),
            (r"\bml\b", "మిల్లీలీటర్లు"),
            (r"\btablets?\b", "టాబ్లెట్లు"),
            (r"\s+", " ")
        ]
        for pattern, repl in telugu_rules:
            cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
    elif lang == "hi":
        # Hindi Normalization
        hindi_rules = [
            (r"\bBP\b", "बीपी"),
            (r"\bSugar\b", "शुगर"),
            (r"\bECG\b", "ईसीजी"),
            (r"\bOPD\b", "ओपीडी"),
            (r"\b0\s*-\s*10\b", "शून्य से दस"),
            (r"\b1\s*-\s*2\b", "एक से दो"),
            (r"\b2\s*-\s*3\b", "दो से तीन"),
            (r"\s+", " ")
        ]
        for pattern, repl in hindi_rules:
            cleaned = re.sub(pattern, repl, cleaned, flags=re.IGNORECASE)
    else:
        cleaned = re.sub(r"\s+", " ", cleaned)

    return cleaned.strip()

@router.post("/tts", summary="Generate Natural Neural Voice Audio with SHA-256 Caching")
async def generate_neural_tts(payload: TTSRequest):
    """
    Synthesize high-fidelity Indian Neural TTS audio (Telugu, Hindi, Odia, English).
    Uses calibrated natural speech rate (default +0%) and SHA-256 caching for instant <5ms playback.
    """
    raw_text = (payload.text or "").strip()
    if not raw_text:
        return JSONResponse(status_code=400, content={"error": "Text cannot be empty"})

    lang = payload.language.lower()
    text = _clean_text_for_tts(raw_text, language=lang)
    if not text:
        text = raw_text

    voice = payload.voice or TTS_VOICE_MAP.get(lang, TTS_VOICE_MAP["en"])
    rate = payload.rate or "+0%"
    pitch = payload.pitch or "+0Hz"

    # Compute deterministic cache key including speech rate
    cache_key = hashlib.sha256(f"{lang}:{voice}:{rate}:{pitch}:{text}".encode("utf-8")).hexdigest()

    if cache_key in _tts_audio_cache:
        logger.info(f"TTS cache hit for [{lang}] rate={rate} ({len(text)} chars)")
        return Response(content=_tts_audio_cache[cache_key], media_type="audio/mpeg", headers={"X-Cache": "HIT"})

    try:
        import edge_tts
        communicate = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
        audio_buffer = bytearray()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_buffer.extend(chunk["data"])

        audio_bytes = bytes(audio_buffer)
        if audio_bytes:
            # Store in cache (limit max 1000 items to bound memory)
            if len(_tts_audio_cache) > 1000:
                _tts_audio_cache.clear()
            _tts_audio_cache[cache_key] = audio_bytes
            logger.info(f"TTS generated & cached for [{lang}] rate={rate} ({len(audio_bytes)} bytes)")
            return Response(content=audio_bytes, media_type="audio/mpeg", headers={"X-Cache": "MISS"})

        return JSONResponse(status_code=500, content={"error": "Empty audio generated"})

    except Exception as e:
        logger.error(f"TTS synthesis error: {e}")
        return JSONResponse(status_code=500, content={"error": f"TTS synthesis failed: {str(e)}"})

