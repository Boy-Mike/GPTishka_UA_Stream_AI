# twitch_diag.py
# -*- coding: utf-8 -*-
import asyncio
import os
import socket
import time
import traceback
from tkinter import Tk, messagebox

from dotenv import load_dotenv

# optional: twitchio для реальної перевірки
try:
    from twitchio.ext import commands

    HAS_TWITCHIO = True
except Exception:
    HAS_TWITCHIO = False

load_dotenv()


def info(msg):  # для компактного логування в messagebox
    return msg + "\n"


def check_env():
    logs = ""
    ok = True

    need = ["TMI_TOKEN", "BOT_NICK", "CHANNEL"]
    missing = [k for k in need if not os.getenv(k)]
    if missing:
        ok = False
        logs += info("❌ В .env відсутні: " + ", ".join(missing))
    else:
        logs += info("✅ .env знайдено: TMI_TOKEN, BOT_NICK, CHANNEL")

    token = os.getenv("TMI_TOKEN", "")
    if not token.startswith("oauth:"):
        ok = False
        logs += info("❌ TMI_TOKEN має виглядати як: oauth:xxxxxxxx")
    else:
        logs += info("✅ Формат TMI_TOKEN ок")

    ch = os.getenv("CHANNEL", "")
    if ch != ch.lower():
        logs += info(f"ℹ️ CHANNEL приведено до нижнього регістру: {ch.lower()}")
        os.environ["CHANNEL"] = ch.lower()
    else:
        logs += info("✅ CHANNEL у нижньому регістрі")

    nick = os.getenv("BOT_NICK", "")
    if not nick:
        ok = False
    else:
        logs += info(f"ℹ️ BOT_NICK: {nick}")

    return ok, logs


def check_network():
    logs = ""
    ok = True
    host = "irc-ws.chat.twitch.tv"
    port = 443
    try:
        s = socket.create_connection((host, port), timeout=5)
        s.close()
        logs += info("✅ Мережа: доступ до irc-ws.chat.twitch.tv:443 є")
    except Exception as e:
        ok = False
        logs += info(f"❌ Немає доступу до {host}:443 — {e}")
    return ok, logs


async def _irc_probe():
    """
    Легкий пробний конект до Twitch IRC WS і JOIN + PRIVMSG.
    Повертає (ok, logs)
    """
    logs = ""
    if not HAS_TWITCHIO:
        return (
            False,
            "❌ Модуль twitchio не встановлено. Встанови: pip install twitchio\n",
        )

    token = os.getenv("TMI_TOKEN")
    nick = os.getenv("BOT_NICK")
    channel = os.getenv("CHANNEL")

    # Bot with minimal handlers
    ready_flag = {"connected": False, "sent": False}

    class ProbeBot(commands.Bot):
        def __init__(self):
            super().__init__(token=token, prefix="!", initial_channels=[channel])

        async def event_ready(self):
            ready_flag["connected"] = True

        async def event_message(self, message):
            # echo/спам нам не потрібні
            pass

    bot = ProbeBot()

    async def runner():
        try:
            t = asyncio.create_task(bot.start())
            # чекаємо READY
            t0 = time.time()
            while time.time() - t0 < 8:
                await asyncio.sleep(0.2)
                if ready_flag["connected"]:
                    break
            if not ready_flag["connected"]:
                return (
                    False,
                    "❌ Не вдалось залогінитись/приєднатися (перевір TMI_TOKEN, обмеження чату)\n",
                )

            # відсилаємо коротке повідомлення
            try:
                chan = bot.get_channel(os.getenv("CHANNEL"))
                if chan is None:
                    # Якщо twitchio ще не примонтував канал, просто через send, назва через #
                    await bot.connected_channels[0].send("Тест: бот онлайн ✅")
                else:
                    await chan.send("Тест: бот онлайн ✅")
                ready_flag["sent"] = True
            except Exception as e:
                return False, f"❌ Не вдалось надіслати повідомлення: {e}\n"

            # коротка пауза і стоп
            await asyncio.sleep(1.5)
            await bot.close()
            return (
                True,
                "✅ Підключення до IRC ок і повідомлення надіслано (може бути затримка відображення)\n",
            )
        except Exception as e:
            return False, f"❌ Помилка IRC: {e}\n{traceback.format_exc()}"

    try:
        return await runner()
    except Exception as e:
        return False, f"❌ Критична помилка діагностики: {e}\n"


def main():
    root = Tk()
    root.withdraw()  # без головного вікна

    all_ok = True
    out = "🔎 Діагностика Twitch\n\n"

    ok, logs = check_env()
    all_ok &= ok
    out += logs + "\n"

    ok, logs = check_network()
    all_ok &= ok
    out += logs + "\n"

    ok, logs = asyncio.run(_irc_probe())
    all_ok &= ok
    out += logs

    icon = messagebox.showinfo if all_ok else messagebox.showwarning
    icon("Діагностика Twitch", out)


if __name__ == "__main__":
    main()
