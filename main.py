# coding: utf-8
"""
ai_tts_standalone.py — мінімалістичний, стабільний скрипт:
- завантажує ключі з .env
- визначає мову (uk/pl/en) з fallback'ом
- питає OpenAI (gpt-4o-mini) з безпечним обробленням квот 429
- озвучує відповідь через ElevenLabs (новий SDK), відтворює через playsound
"""

import os
ELEVEN_OUTPUT = os.getenv('ELEVEN_OUTPUT','mp3_44100_128')
USE_OPENAI = (os.getenv('DISABLE_OPENAI','0') != '1')
import time
import tempfile
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI
from elevenlabs import ElevenLabs
from playsound import playsound  # plays mp3 на Windows

# -------- langdetect з безпечним fallback --------
try:
    from langdetect import detect as _detect

    def detect_language(text: str) -> str:
        try:
            return _detect(text)
        except Exception:
            return "en"

except Exception:
    def detect_language(text: str) -> str:
        return "en"


# -------- завантажуємо .env --------
load_dotenv()

# -------- ключі/ID --------
OPENAI_KEY = os.getenv("OPENAI_API_KEY", "").strip()
ELEVEN_KEY = (os.getenv("ELEVEN_API_KEY") or os.getenv("ELEVENLABS_API_KEY") or "").strip()
VOICE_ID_UA = os.getenv("VOICE_ID_UA", "").strip()
VOICE_ID_EN = os.getenv("VOICE_ID_EN", "").strip()

# -------- sanity-check ключів --------
_missing = []
if not OPENAI_KEY:
    _missing.append("OPENAI_API_KEY")
if not ELEVEN_KEY:
    _missing.append("ELEVEN_API_KEY (або ELEVENLABS_API_KEY)")
if not VOICE_ID_UA:
    _missing.append("VOICE_ID_UA")
if not VOICE_ID_EN:
    _missing.append("VOICE_ID_EN")
if _missing:
    raise RuntimeError("❌ В .env відсутні змінні: " + ", ".join(_missing))

# -------- клієнти --------
oai = OpenAI(api_key=OPENAI_KEY)
tts = ElevenLabs(api_key=ELEVEN_KEY)

# -------- системні промпти --------
PROMPTS = {
    "uk": "Ти — дружній український AI-асистент на стрімі. Відповідай коротко і по суті.",
    "pl": "Jesteś przyjaznym asystentem AI na transmisji. Odpowiadaj krótko i konkretnie.",
    "en": "You are a friendly AI assistant for a livestream. Keep answers concise and useful.",
}

# -------- нормалізація коду мови --------
def normalize_lang(code: Optional[str]) -> str:
    code = (code or "en").lower()
    if code.startswith(("uk", "ua")):
        return "uk"
    if code.startswith("pl"):
        return "pl"
    return "en"


# -------- OpenAI відповідач з обробкою 429 --------
ALLOW_NO_QUOTA = True  # якщо 429 — не валимо потік, а даємо запасну відповідь

def get_response(user_text: str, lang: str) -> str:
    lang = normalize_lang(lang)
    system_prompt = PROMPTS.get(lang, PROMPTS["en"])

    try:
        resp = oai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
            max_tokens=200,
            temperature=0.6,
        )
        txt = (resp.choices[0].message.content or "").strip()
        if not txt:
            raise ValueError("empty OpenAI message")
        return txt

    except Exception as e:
        msg = str(e)
        # недостатня квота/білінг
        if (
            "insufficient_quota" in msg
            or "exceeded your current quota" in msg
            or "code: 429" in msg
        ):
            if ALLOW_NO_QUOTA:
                fallback = {
                    "uk": "Наразі маю ліміт запитів. Продовжую в мінімальному режимі!",
                    "pl": "Limit zapytań osiągnięty. Lecę w trybie awaryjnym!",
                    "en": "Quota reached for now. Continuing in fallback mode!",
                }
                return fallback.get(lang, fallback["en"])
            else:
                raise
        # інші помилки — повертаємо короткий fallback
        return {
            "uk": "Сталася помилка під час відповіді. Спробуємо ще раз пізніше.",
            "pl": "Wystąpił błąd podczas odpowiedzi. Spróbujemy później.",
            "en": "There was an error generating a reply. Let's try later.",
        }.get(lang, "There was an error.")


# -------- Озвучка через ElevenLabs -> MP3 -> playsound --------
def speak(text: str, lang: str) -> None:
    lang = normalize_lang(lang)
    voice_id = VOICE_ID_UA if lang == "uk" else VOICE_ID_EN

    # отримуємо поток mp3-байтів, збираємо в один буфер
    stream = tts.text_to_speech.convert(
        voice_id=voice_id,
        model_id="eleven_multilingual_v2",
        text=text,
        output_format=ELEVEN_OUTPUT,
    )
    audio_bytes = b"".join(chunk for chunk in stream if chunk)

    # пишемо у тимчасовий файл і відтворюємо
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
        f.write(audio_bytes)
        tmp_mp3 = f.name

    try:
        playsound(tmp_mp3)
    finally:
        try:
            os.remove(tmp_mp3)
        except Exception:
            pass


# -------- Обробка одного повідомлення --------
def handle_message(message: str) -> None:
    lang = normalize_lang(detect_language(message))
    reply = get_response(message, lang)
    print(f"[{lang}] {reply}")
    speak(reply, lang)


# -------- Локальний тест --------
if __name__ == "__main__":
    samples = ["Привіт! Як справи?", "Hey, how are you?", "Siema, co tam?"]
    for s in samples:
        handle_message(s)
        time.sleep(1)
