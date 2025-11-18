# coding: utf-8
"""
Diagnostics for GPTishka_UA_Stream_AI
-------------------------------------
Перевірки:
  --env         : ключі та .env
  --deps        : версії Python/модулів
  --twitch      : підключення до Twitch IRC (wss)
  --youtube     : базові токени/налаштування YouTube
  --selfcheck   : короткий зведений прогін (env + deps)
  --all         : повний прогін (env + deps + twitch + youtube)

Логи пишуться в logs/diagnostics.log і дублюються в консоль.
Безпечний до відсутності деяких залежностей (напр. websockets).
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

# --- налаштування шляхів
ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / ".env"
LOGS_DIR = ROOT / "logs"
LOGS_DIR.mkdir(exist_ok=True)
LOG_PATH = LOGS_DIR / "diagnostics.log"

# --- простенький логер (без сторонніх бібліотек)
class Logger:
    def __init__(self, path: Path):
        self.path = path

    def _write(self, level: str, msg: str):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{timestamp}] [{level.upper():7}] {msg}"
        # до файлу
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
        # в консоль
        print(line)

    def info(self, msg: str): self._write("info", msg)
    def warn(self, msg: str): self._write("warning", msg)
    def error(self, msg: str): self._write("error", msg)
    def sep(self, title: str = ""):
        bar = "-" * 78
        if title:
            self.info(bar)
            self.info(f"== {title}")
        self.info(bar)


logger = Logger(LOG_PATH)


# --- утиліти
def load_env_file(path: Path) -> Dict[str, str]:
    """Грубувате, але надійне завантаження .env (рядки K=V, без експорту)."""
    env: Dict[str, str] = {}
    if not path.exists():
        return env
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def getenv(key: str, default: str = "") -> str:
    """os.getenv з безпечним .strip()."""
    return (os.getenv(key) or default).strip()


def human_bool(value: bool) -> str:
    return "OK" if value else "FAIL"


def version_of(module_name: str) -> Optional[str]:
    try:
        mod = __import__(module_name)
        ver = getattr(mod, "__version__", None)
        if ver is None:
            # деякі пакети зберігають версію інакше
            ver = getattr(mod, "VERSION", None)
        return str(ver) if ver is not None else "unknown"
    except Exception:
        return None


# --- перевірка ENV
REQUIRED_ENV = [
    "OPENAI_API_KEY",
    # один з двох ключів для ElevenLabs
    # ELEVEN_API_KEY або ELEVENLABS_API_KEY
    "TWITCH_TOKEN",
    "TWITCH_BOT_USERNAME",
]
OPTIONAL_ENV = [
    "VOICE_ID_UA",
    "VOICE_ID_EN",
    "YT_API_KEY",
    "YT_OAUTH_ACCESS_TOKEN",
    "YT_CHANNEL_ID",
]

def check_env() -> Tuple[bool, Dict[str, str]]:
    logger.sep("ENV CHECK")
    # 1) зібрати значення з os.environ та .env
    file_env = load_env_file(ENV_PATH)
    if file_env:
        logger.info(f".env: знайдено {len(file_env)} ключ(і/ів)")
    else:
        logger.warn(".env: файл не знайдено або порожній")

    # Підказка: якщо в os.environ пусто — заповнимо їх з файлу
    for k, v in file_env.items():
        if os.getenv(k) is None:
            os.environ[k] = v

    # 2) обов'язкові ключі
    ok = True
    report: Dict[str, str] = {}

    # ElevenLabs key може бути в одній із змінних
    eleven = getenv("ELEVEN_API_KEY") or getenv("ELEVENLABS_API_KEY")
    if not eleven:
        logger.error("ELEVEN_API_KEY/ELEVENLABS_API_KEY: відсутній")
        ok = False
    else:
        report["ELEVEN_API_KEY"] = "set"

    for key in REQUIRED_ENV:
        val = getenv(key)
        if not val:
            ok = False
            logger.error(f"{key}: відсутній")
            report[key] = "missing"
        else:
            report[key] = "set"

    for key in OPTIONAL_ENV:
        val = getenv(key)
        if val:
            report[key] = "set"
            logger.info(f"{key}: set")
        else:
            report[key] = "empty"
            logger.warn(f"{key}: пусто (не обов'язково)")

    # 3) форматні перевірки
    twitch_token = getenv("TWITCH_TOKEN")
    if twitch_token and not twitch_token.lower().startswith("oauth:"):
        logger.warn("TWITCH_TOKEN: очікується формат 'oauth:xxxxxxxx'")
    username = getenv("TWITCH_BOT_USERNAME")
    if username and not re.fullmatch(r"[A-Za-z0-9_]{3,25}", username):
        logger.warn("TWITCH_BOT_USERNAME: дивний формат (перевір нік)")

    logger.info(f"ENV status: {human_bool(ok)}")
    return ok, report


# --- перевірка залежностей
REQ_MODULES = [
    ("websockets", True),   # потрібен для twitch
    ("requests", False),
    ("python-dotenv", False),
]

def check_deps() -> bool:
    logger.sep("DEPS CHECK")
    py = sys.version.replace("\n", " ")
    logger.info(f"Python: {py}")

    all_ok = True
    for mod, critical in REQ_MODULES:
        ver = version_of(mod)
        if ver is None:
            msg = f"{mod}: НЕ встановлено"
            all_ok = all_ok and (not critical)
            (logger.error if critical else logger.warn)(msg)
        else:
            logger.info(f"{mod}: {ver}")
    logger.info(f"DEPS status: {human_bool(all_ok)}")
    return all_ok


# --- Twitch IRC перевірка через WebSocket
TWITCH_WS_URL = "wss://irc-ws.chat.twitch.tv:443"
WELCOME_TIMEOUT = 6.0
PING_INTERVAL = 5.0

async def twitch_handshake() -> bool:
    try:
        import websockets
    except Exception as e:
        logger.error(f"websockets не встановлено: {e}")
        return False

    token = getenv("TWITCH_TOKEN")
    nick  = getenv("TWITCH_BOT_USERNAME")

    if not token or not nick:
        logger.error("TWITCH_TOKEN / TWITCH_BOT_USERNAME порожні")
        return False

    logger.sep("TWITCH CHECK")
    logger.info(f"Підключення до {TWITCH_WS_URL} ...")

    try:
        async with websockets.connect(
            TWITCH_WS_URL,
            ping_interval=None,
            close_timeout=2
        ) as ws:
            await ws.send(f"PASS {token}\r\n")
            await ws.send(f"NICK {nick}\r\n")
            await ws.send("CAP REQ :twitch.tv/tags twitch.tv/commands\r\n")

            got_welcome = False
            t0 = time.time()

            while time.time() - t0 < WELCOME_TIMEOUT:
                try:
                    msg = await asyncio.wait_for(ws.recv(), timeout=1.0)
                except asyncio.TimeoutError:
                    # періодично відправляємо PING, щоб одержати відповідь
                    await ws.send("PING :tmi.twitch.tv\r\n")
                    continue

                text = str(msg)
                if " 001 " in text and "Welcome" in text:
                    got_welcome = True
                    logger.info("Отримано WELCOME від Twitch IRC")
                    break
                if text.startswith("PING"):
                    await ws.send("PONG :tmi.twitch.tv\r\n")

            await ws.close()

            if not got_welcome:
                logger.error("WELCOME не отримано вчасно")
                return False

            logger.info("Twitch IRC: OK")
            return True

    except Exception as e:
        logger.error(f"Twitch IRC помилка: {e}")
        return False


# --- YouTube (без мережі: мінімальні перевірки)
def check_youtube_tokens() -> bool:
    logger.sep("YOUTUBE CHECK")
    yt_api = getenv("YT_API_KEY")
    yt_oauth = getenv("YT_OAUTH_ACCESS_TOKEN")
    ch_id = getenv("YT_CHANNEL_ID")

    ok = True

    if not yt_api and not yt_oauth:
        logger.warn("Немає ні YT_API_KEY, ні YT_OAUTH_ACCESS_TOKEN")
        ok = False
    else:
        logger.info("Знайдено хоча б один спосіб авторизації YouTube")

    if yt_api and len(yt_api) < 20:
        logger.warn("YT_API_KEY виглядає підозріло коротким")

    if yt_oauth and len(yt_oauth) < 20:
        logger.warn("YT_OAUTH_ACCESS_TOKEN виглядає підозріло коротким")

    if not ch_id:
        logger.warn("YT_CHANNEL_ID не заданий (не критично для читання чату)")

    logger.info(f"YouTube status: {human_bool(ok)}")
    return ok


# --- selfcheck / full
async def run_selfcheck() -> bool:
    env_ok, _ = check_env()
    deps_ok = check_deps()
    return env_ok and deps_ok


async def run_all() -> bool:
    env_ok, _ = check_env()
    deps_ok = check_deps()
    tw_ok = await twitch_handshake()
    yt_ok = check_youtube_tokens()
    return env_ok and deps_ok and tw_ok and yt_ok


# --- CLI
def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Diagnostics for GPTishka_UA_Stream_AI",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    p.add_argument("--env", action="store_true", help="перевірити .env та ключі")
    p.add_argument("--deps", action="store_true", help="перевірити залежності")
    p.add_argument("--twitch", action="store_true", help="перевірити Twitch IRC (wss)")
    p.add_argument("--youtube", action="store_true", help="перевірити YouTube токени")
    p.add_argument("--selfcheck", action="store_true", help="env + deps")
    p.add_argument("--all", action="store_true", help="повний прогін")
    return p.parse_args(argv)


async def main():
    args = parse_args()

    # якщо нічого не задано — selfcheck за замовчуванням
    if not any([args.env, args.deps, args.twitch, args.youtube, args.selfcheck, args.all]):
        args.selfcheck = True

    logger.sep("GPTishka Diagnostics")

    overall_ok = True

    if args.env:
        ok, _ = check_env()
        overall_ok = overall_ok and ok

    if args.deps:
        ok = check_deps()
        overall_ok = overall_ok and ok

    if args.twitch:
        ok = await twitch_handshake()
        overall_ok = overall_ok and ok

    if args.youtube:
        ok = check_youtube_tokens()
        overall_ok = overall_ok and ok

    if args.selfcheck:
        ok = await run_selfcheck()
        overall_ok = overall_ok and ok

    if args.all:
        ok = await run_all()
        overall_ok = overall_ok and ok

    logger.sep("RESULT")
    if overall_ok:
        logger.info("DIAGNOSTICS: OK")
        sys.exit(0)
    else:
        logger.error("DIAGNOSTICS: FAIL")
        sys.exit(1)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.warn("Перервано користувачем.")
