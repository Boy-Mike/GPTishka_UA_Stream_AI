# GPTішка_UA Stream AI (Twitch + LLM + ElevenLabs TTS)

## Швидкий старт
1) Встанови Python 3.10+
2) Клонуй/скопіюй папку та встанови залежності:
```
pip install -r requirements.txt
```
3) Створи `.env` з `.env.example` (заповни ключі Twitch/OpenAI/ElevenLabs).
4) Запусти бота:
```
python main.py
```
5) Команди в чаті:
- `!ping` — перевірка
- `!say Привіт, чат!` — озвучити фразу українською
- `!gpt Як справи?` — відповідь від LLM + озвучка
- `!brain on|off` — увімк/вимк автономні короткі репліки
- `!remember текст` — додати спогад у локальну памʼять
- `!mem запит` — знайти релевантні спогади

## OBS звук
- Простий варіант: додай **Audio Output Capture** (системний звук).
- Ідеальний: встанови **VB-Cable**, у Windows направ **відтворення** на `CABLE Input`, у OBS додай **Mic/Aux = CABLE Output` — так голос піде окремою доріжкою.

## Пам’ять
- SQLite: `memory/brain.db`
- Векторний індекс (Chroma): `memory/chroma/`

Бекапни ці файли для збереження «особистості» бота.
