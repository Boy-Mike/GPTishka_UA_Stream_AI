import os
import time

import pytchat
import requests
from dotenv import load_dotenv
from openai import OpenAI
from playsound import playsound, PlaysoundException

# Завантаження .env
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ELEVEN_API_KEY = os.getenv("ELEVEN_API_KEY")
ELEVEN_VOICE_ID = os.getenv("ELEVEN_VOICE_ID")

# Ініціалізація OpenAI
client = OpenAI(api_key=OPENAI_API_KEY)

# === ID твого поточного стріму (заміни при потребі) ===
YOUTUBE_LIVE_ID = "idXmXz7zM1o"

print(f"🎥 GPTішка_UA підключається до YouTube-чату: {YOUTUBE_LIVE_ID}")


# === Функція генерації відповіді GPT ===
def generate_reply(prompt):
    response = client.chat.completions.create(
        model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content


# === Функція озвучки через ElevenLabs ===
def speak(text):
    try:
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE_ID}/stream"
        headers = {"xi-api-key": ELEVEN_API_KEY, "Content-Type": "application/json"}
        data = {
            "text": text,
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.8},
        }

        response = requests.post(url, headers=headers, json=data)
        if response.status_code == 200:
            with open("gpt_voice.mp3", "wb") as f:
                f.write(response.content)
            playsound("gpt_voice.mp3")
        else:
            print("⚠️ Помилка озвучки:", response.text)
    except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
        print("⚠️ Speak Request Error:", e)
    except (OSError, PlaysoundException) as e:
        print("⚠️ Speak I/O or playback Error:", e)


# === Підключення до чату YouTube ===
chat = pytchat.create(video_id=YOUTUBE_LIVE_ID)

print("✅ GPTішка_UA слухає чат... (напиши 'GPT', щоб отримати відповідь)")

while chat.is_alive():
    for c in chat.get().sync_items():
        username = c.author.name
        chat_message = c.message
        print(f"{username}: {chat_message}")

        # GPT реагує тільки, коли згадують його ім’я
        if "GPT" in chat_message or "гпт" in chat_message.lower() or "ҐПТ" in chat_message:
            print("🤖 Генерую відповідь...")
            reply = generate_reply(chat_message)
            print(f"GPTішка_UA: {reply}")
            speak(reply)
    time.sleep(1)
