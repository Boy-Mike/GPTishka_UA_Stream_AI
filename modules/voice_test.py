# coding: utf-8
# Тест голосу через ElevenLabs з виводом на конкретний аудіо-пристрій
import os

import requests
import sounddevice as sd
import soundfile as sf
from dotenv import load_dotenv

# ─── 1) Ключі з .env ───────────────────────────────────────────────────────────
load_dotenv()


def getenv_any(*names: str) -> str:
    for n in names:
        v = os.getenv(n)
        if v:
            return v
    raise RuntimeError(
        f"❌ В .env відсутній ключ (очікував одне з: {', '.join(names)})"
    )


ELEVEN_API_KEY = getenv_any("ELEVENLABS_API_KEY", "ELEVEN_API_KEY")
ELEVEN_VOICE_ID = getenv_any("VOICE_ID_UA", "ELEVEN_VOICE_ID")

# ─── 2) Текст і формат (WAV, бо soundfile не читає MP3) ────────────────────────
TEXT = "Привіт! Це тест голосу GPTішка. Якщо ти мене чуєш — все працює."
MODEL_ID = "eleven_multilingual_v2"
AUDIO_MIME = "audio/wav"  # <-- важливо: WAV, щоб sf.read() відкрив
OUT_FILE = "voice_test.wav"

# ─── 3) Генерація аудіо ────────────────────────────────────────────────────────
print("🔄 Запит до ElevenLabs…")
url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE_ID}"
headers = {
    "xi-api-key": ELEVEN_API_KEY,
    "accept": AUDIO_MIME,
    "content-type": "application/json",
}
payload = {
    "text": TEXT,
    "model_id": MODEL_ID,
    "voice_settings": {"stability": 0.5, "similarity_boost": 0.8},
}
resp = requests.post(url, headers=headers, json=payload, timeout=60)
resp.raise_for_status()

with open(OUT_FILE, "wb") as f:
    f.write(resp.content)
print(f"✅ Голос згенеровано: {OUT_FILE}")

# ─── 4) Вибір аудіо-виходу ─────────────────────────────────────────────────────
# ВАРІАНТ A: за назвою
TARGET_DEVICE_NAME = "Głośniki (Realtek(R) Audio)"  # за потреби зміни

# ВАРІАНТ B: за індексом (на твоїй машині дефолт-аут був 11)
TARGET_DEVICE_INDEX = None  # наприклад: 11; або залиш None, щоб шукати по назві

devices = sd.query_devices()
device_id = None

if TARGET_DEVICE_INDEX is not None:
    if 0 <= int(TARGET_DEVICE_INDEX) < len(devices):
        device_id = int(TARGET_DEVICE_INDEX)
    else:
        print(f"⚠ Невірний індекс пристрою: {TARGET_DEVICE_INDEX}")

if device_id is None:
    for idx, dev in enumerate(devices):
        if TARGET_DEVICE_NAME.lower() in dev["name"].lower():
            device_id = idx
            break

if device_id is None:
    print("⚠ Не знайдено вихідний пристрій:", TARGET_DEVICE_NAME)
    print("Список доступних пристроїв (idx — name):")
    for i, d in enumerate(devices):
        print(f"{i:>3} — {d['name']}")
    raise SystemExit(1)

# ─── 5) Відтворення ────────────────────────────────────────────────────────────
data, samplerate = sf.read(OUT_FILE, dtype="float32")
print(f"🔊 Відтворюю через → [{device_id}] {devices[device_id]['name']}")
sd.play(data, samplerate, device=device_id)
sd.wait()
print("✅ Тест завершено!")
