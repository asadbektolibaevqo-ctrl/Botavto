import logging
import httpx
from config import GEMINI_API_KEY

logger = logging.getLogger(__name__)

MODEL = "gemini-2.5-flash-lite"
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"

JOB_KEYWORDS = [
    "ish", "vakansiya", "kerak", "xodim", "ishchi", "lavozim",
    "maosh", "oylik", "resume", "rezume", "jamoa", "mutaxassis",
    "jumis", "bos orin", "bo'sh o'rin", "vacancy", "job", "работа", "вакансия"
]


def _keyword_fallback(text: str) -> bool:
    low = text.lower()
    return any(k in low for k in JOB_KEYWORDS)


async def classify_is_job(text: str) -> bool:
    if not text or not text.strip():
        return False

    if not GEMINI_API_KEY:
        return _keyword_fallback(text)

    prompt = (
        "Quyidagi xabar ish e'loni (vakansiya / xodim qidirish) ekanligini aniqla. "
        "Faqat 'YES' yoki 'NO' deb javob ber.\n\n"
        f"Xabar:\n{text[:2000]}"
    )

    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                GEMINI_URL,
                params={"key": GEMINI_API_KEY},
                headers={"content-type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.0, "maxOutputTokens": 10},
                },
            )
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        answer = "".join(p.get("text", "") for p in parts).strip().upper()

        if answer.startswith("YES"):
            return True
        if answer.startswith("NO"):
            return False
        return _keyword_fallback(text)
    except Exception:
        logger.exception("Gemini klassifikatsiya xatosi, kalit so'zga o'tildi")
        return _keyword_fallback(text)


async def translate_to_karakalpak(text: str) -> str:
    """Agar e'lon allaqachon qoraqalpoq tilida bo'lsa (kirill yoki lotin alifbosida
    farqi yo'q), unga tegmaydi. Boshqa tillardagi (masalan, o'zbekcha yoki ruscha)
    e'lonlarni qoraqalpoq tiliga o'giradi."""
    if not text or not text.strip() or not GEMINI_API_KEY:
        return text

    prompt = (
        "Quyidagi ish e'lonini tekshir.\n"
        "1. Agar matn allaqachon QORAQALPOQ tilida yozilgan bo'lsa (kirill yoki lotin alifbosida "
        "bo'lishidan qat'i nazar), matnga UMUMAN TEGMA va o'zini aynan o'zgartirmasdan qaytar.\n"
        "2. Agar matn boshqa tilda (masalan, o'zbekcha, ruscha va h.k.) bo'lsa, tabiiy "
        "qoraqalpoq tiliga tarjima qil.\n"
        "Qoidalar:\n"
        "- Tarjima qilganda telefon raqamlar, @username, havolalar, manzillar, ish vaqti "
        "va maosh raqamlarini o'zgartirma.\n"
        "- Hech qanday izoh yoki kirish so'zi qo'shma, faqat yakuniy matnni qaytar.\n\n"
        f"E'lon:\n{text[:3500]}"
    )

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            resp = await client.post(
                GEMINI_URL,
                params={"key": GEMINI_API_KEY},
                headers={"content-type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.1, "maxOutputTokens": 1500},
                },
            )
            resp.raise_for_status()
            data = resp.json()

        candidates = data.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        result = "".join(
            p.get("text", "") for p in parts if isinstance(p.get("text"), str)
        ).strip()
        return result or text
    except Exception:
        logger.exception("Qoraqalpoq tiliga tarjima qilishda xatolik, asl matn qoldirildi")
        return text
              
