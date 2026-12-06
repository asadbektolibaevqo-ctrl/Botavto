import logging
import httpx
from config import GEMINI_API_KEY

logger = logging.getLogger(__name__)

MODEL = "gemini-2.5-flash"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"


async def ask_gemini(text: str) -> str:
    """Admin bot bilan oddiy yozishganda, har qanday savolga Gemini orqali
    javob qaytaradi (ish e'loni klassifikatsiyasidan mustaqil, alohida)."""
    if not GEMINI_API_KEY:
        return "Gemini API kaliti sozlanmagan (GEMINI_API_KEY)."

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                GEMINI_URL,
                params={"key": GEMINI_API_KEY},
                headers={"content-type": "application/json"},
                json={
                    "contents": [
                        {
                            "parts": [{"text": text}],
                        }
                    ],
                    "generationConfig": {
                        "maxOutputTokens": 1024,
                    },
                },
            )
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates") or []
        parts = (
            candidates[0]
            .get("content", {})
            .get("parts", [])
        ) if candidates else []

        reply = "".join(
            p.get("text", "")
            for p in parts
            if isinstance(p.get("text"), str)
        ).strip()
        return reply or "Javob ololmadim."
    except Exception:
        logger.exception("Gemini API chat so'rovi muvaffaqiyatsiz")
        return "Kechirasiz, hozir javob bera olmadim. Birozdan so'ng qayta urinib ko'ring."
      
