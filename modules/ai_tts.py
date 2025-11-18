# ai_tts.py
# coding: utf-8
import os
import time

from dotenv import load_dotenv
from elevenlabs import ElevenLabs  # play не потрібен
from openai import OpenAI

# --- autodetect мови з фолбеком ---
try:
    from langdetect import detect as _detect

    def detect_language(text: str) -> str:
        try:
            return _detect(text)
        except Exception:
            return "en"

except Exception:

    def detect_language(_text: str) -> str:
        return "en"


# === .env ===
load_dotenv()
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
ELEVEN_KEY = os.getenv("ELEVEN_API_KEY") or os.getenv("ELEVENLABS_API_KEY")
VOICE_ID_UA = os.getenv("VOICE_ID_UA")
VOICE_ID_EN = os.getenv("VOICE_ID_EN")

missing = []
if not OPENAI_KEY:
    missing.append("OPENAI_API_KEY")
if not ELEVEN_KEY:
    missing.append("ELEVEN_API_KEY")
if not VOICE_ID_UA:
    missing.append("VOICE_ID_UA")
if not VOICE_ID_EN:
    missing.append("VOICE_ID_EN")
if missing:
    raise RuntimeError("❌ В .env відсутні змінні: " + ", ".join(missing))

# === клієнти ===
openai_client = OpenAI(api_key=OPENAI_KEY)
tts = ElevenLabs(api_key=ELEVEN_KEY)

PROMPTS = {
    "uk": "Ти — дружній український AI-асистент на стрімі. Відповідай коротко і з гумором.",
    "pl": "Jesteś przyjaznym i żartobliwym asystentem AI na livestreamie.",
    "en": "You are a friendly and humorous AI livestream assistant.",
}


def normalize_lang(code: str) -> str:
    code = (code or "en").lower()
    if code.startswith(("uk", "ua")):
        return "uk"
    if code.startswith("pl"):
        return "pl"
    return "en"


# === відповідь LLM ===
def get_response(message: str, lang: str) -> str:
    message = (message or "").strip()
    if not message:
        return "Скажи ще раз, будь ласка. 🙂"
    lang = normalize_lang(lang)
    system_prompt = PROMPTS[lang]
    try:
        resp = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
            max_tokens=150,
            temperature=0.6,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception as e:
        print(f"⚠️ OpenAI error: {e}")
        return "Маю технічну паузу, зараз повернуся. 🛠️"


# === озвучка (без simpleaudio) ===
def speak(text: str, lang: str):
    import tempfile
    import wave
    import winsound

    voice_id = VOICE_ID_UA if (lang == "uk" or not VOICE_ID_EN) else VOICE_ID_EN

    try:
        audio_stream = tts.text_to_speech.convert(
            voice_id=voice_id,
            model_id="eleven_multilingual_v2",
            text=text,
            output_format="pcm_22050",  # доступно без Pro
        )
        pcm_bytes = b"".join(chunk for chunk in audio_stream if chunk)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
            with wave.open(f, "wb") as wf:
                wf.setnchannels(1)  # mono
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(22050)  # 22.05 kHz
                wf.writeframes(pcm_bytes)
            tmp_path = f.name

        try:
            winsound.PlaySound(tmp_path, winsound.SND_FILENAME | winsound.SND_NODEFAULT)
        finally:
            try:
                os.remove(tmp_path)
            except:
                pass

    except Exception as e:
        print(f"⚠️ ElevenLabs TTS error: {e}")

        # === обробка одного повідомлення ===


def handle_message(message: str):
    lang = normalize_lang(detect_language(message))
    reply = get_response(message, lang)
    print(f"[{lang}] → {reply}")
    speak(reply, lang)
    return reply


if __name__ == "__main__":
    print("🚀 Тест TTS запущено...")
    test_msgs = ["Привіт! Як справи?", "Hey, how are you?", "Siema, co tam?"]
    for m in test_msgs:
        print("📨 Вхідне:", m)
        handle_message(m)
        time.sleep(1)
    print("✅ Тест завершено.")
