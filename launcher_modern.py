# launcher_modern.py — панель у стилі макету (Tkinter, кольорові кнопки)
# -*- coding: utf-8 -*-

from __future__ import annotations

import datetime as dt
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable, Optional, Tuple, Dict, List

from tkinter import (
    BOTH,
    DISABLED,
    END,
    LEFT,
    NORMAL,
    RIGHT,
    TOP,
    YES,
    Button,
    Frame,
    Label,
    Text,
    Tk,
    X,
    messagebox,
)

# ---------- Шляхи ----------
APP_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
USER_DIR = (
    os.path.dirname(sys.executable)
    if getattr(sys, "frozen", False)
    else os.path.dirname(os.path.abspath(__file__))
)


def rpath(*p: str) -> str:
    return os.path.join(APP_DIR, *p)


def upath(*p: str) -> str:
    return os.path.join(USER_DIR, *p)


REQ = upath("requirements.txt")
ENV = upath(".env")
CFG = upath("config.yaml")
MEM_DIR = upath("memory")
AUTO_FILE = upath("last_update.txt")

TWITCH_PY = rpath("main.py")
YOUTUBE_PY = rpath("youtube_main.py")
VOICE_TEST_PY = rpath("voice_test.py")
SELFTEST_PY = rpath("selfcheck_bot.py")  # 🆕 самотест

# ---------- Кольори ----------
COL_BG = "#121316"
COL_PANEL = "#1b1e23"
COL_LINE = "#2a2f37"
COL_TEXT = "#eaecef"
COL_MUTED = "#a7b0be"

COL_TWITCH = "#6441a5"
COL_YT = "#111111"
COL_TEST = "#12a150"
COL_NEUTRAL = "#2b7fff"
COL_ORANGE = "#f59e0b"
COL_GRAYBTN = "#2a2f37"
COL_SELF = "#0ea5e9"  # 🆕 блакитна для самотесту

# ---------- Утиліти для .env ----------
def read_env_pairs() -> Dict[str, str]:
    d: Dict[str, str] = {}
    if not os.path.exists(ENV):
        return d
    with open(ENV, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            d[k.strip()] = v.strip()
    return d

def getenv_alias(env_map: Dict[str, str] | None, *names: str, default: str = "") -> str:
    """Читає значення першої присутньої змінної із переліку і повертає .strip()"""
    if env_map is None:
        env_map = read_env_pairs()
    for n in names:
        v = env_map.get(n)
        if v and str(v).strip():
            return str(v).strip()
    return default

# ---------- Ключі/аліаси ----------
# Логічна назва → список можливих ключів у .env (у порядку пріоритету)
REQUIRED_KEYS: Dict[str, List[str]] = {
    "OPENAI_API_KEY": ["OPENAI_API_KEY"],
    "ELEVEN_API_KEY": ["ELEVENLABS_API_KEY", "ELEVEN_API_KEY"],
    "VOICE_ID_UA": ["VOICE_ID_UA", "ELEVEN_VOICE_ID"],
    "VOICE_ID_EN": ["VOICE_ID_EN"],
    # Токени Twitch
    "TMI_TOKEN": ["TMI_TOKEN", "TWITCH_TOKEN", "OAUTH_TOKEN"],
    # Нік бота — нова назва TWITCH_BOT_USERNAME, але підтримуємо старі
    "BOT_NICK": ["TWITCH_BOT_USERNAME", "BOT_NICK", "TWITCH_NICK", "NICK"],
    # Канал — нова назва TWITCH_CHANNEL
    "CHANNEL": ["TWITCH_CHANNEL", "CHANNEL", "CHANNEL_NAME"],
    # YouTube ключ (не обов'язковий, але перевіряємо наявність файлів)
    "YOUTUBE_API_KEY": ["YOUTUBE_API_KEY"],
}

# ---------- Утиліти ----------
def ensure_mem() -> None:
    os.makedirs(MEM_DIR, exist_ok=True)


def read_config() -> Dict:
    if not os.path.exists(CFG):
        return {}
    try:
        import yaml

        with open(CFG, "r", encoding="utf-8", errors="ignore") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


def check_env_files_and_keys() -> Tuple[str, bool]:
    missing_files = []
    if not os.path.exists(ENV):
        missing_files.append(".env")
    if not os.path.exists(CFG):
        missing_files.append("config.yaml")
    if missing_files:
        return ("⚠️ Відсутні файли: " + ", ".join(missing_files), False)

    env = read_env_pairs()
    missing_keys = []
    for logical, aliases in REQUIRED_KEYS.items():
        present = any((k in env and str(env[k]).strip() != "") for k in aliases)
        if not present:
            missing_keys.append(logical)
    if missing_keys:
        return ("⚠️ У .env відсутні значення: " + ", ".join(missing_keys), False)
    return ("✅ .env / config.yaml — OK", True)


def open_with_default_app(path: str) -> None:
    try:
        os.startfile(path)  # type: ignore[attr-defined]
    except Exception as e:
        messagebox.showerror("Відкрити файл", str(e))


def run_popen(
    cmd: list[str],
    title: str = "run",
    console_cb: Optional[Callable[[str], None]] = None,
) -> int:
    """
    Запускає процес без окремого чорного вікна, стрімить stdout у GUI і лог-файл.
    Повертає exit code.
    """
    def _default_console_cb(text: str) -> None:
        print(text, flush=True)

    cb = console_cb or _default_console_cb

    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = logs_dir / f"{title}_{stamp}.log"

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"

    creationflags = 0
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        creationflags = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
        creationflags=creationflags,
    )

    assert proc.stdout is not None
    with log_path.open("w", encoding="utf-8") as f:
        for raw in iter(proc.stdout.readline, b""):
            text = raw.decode("utf-8", "ignore").rstrip()
            cb(text)
            f.write(text + "\n")
            f.flush()

    code = proc.wait()
    cb(f"[exit {code}] → лог: {log_path}")
    return code


def pip_install_requirements() -> None:
    py = sys.executable
    try:
        subprocess.run([py, "-m", "pip", "install", "--upgrade", "pip", "wheel"], check=False)
        res = subprocess.run([py, "-m", "pip", "install", "-r", REQ], check=False)
        messagebox.showinfo(
            "Залежності",
            ("Готово ✅" if res.returncode == 0 else "pip install завершився з помилкою."),
        )
    except Exception as e:
        messagebox.showerror("Помилка pip", str(e))


def autogen_env() -> None:
    lines = []
    if os.path.exists(ENV):
        with open(ENV, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
    present = {
        ln.split("=", 1)[0].strip()
        for ln in lines
        if "=" in ln and not ln.lstrip().startswith("#")
    }
    to_add = []
    for logical, aliases in REQUIRED_KEYS.items():
        canonical = aliases[0]
        if canonical not in present and all(a not in present for a in aliases):
            to_add.append(canonical + "=\n")
    if not os.path.exists(ENV):
        with open(ENV, "w", encoding="utf-8") as f:
            f.write("# --- Auto-generated by launcher ---\n")
            f.writelines(to_add)
    else:
        with open(ENV, "a", encoding="utf-8") as f:
            if to_add:
                f.write("\n# --- Missing keys added by launcher ---\n")
                f.writelines(to_add)
    messagebox.showinfo("Автогенерація", "Оновлено .env:\n" + ("".join(to_add) if to_add else "Все вже є."))


def auto_update_weekly() -> None:
    ensure_mem()
    today = dt.date.today()
    prev: Optional[dt.date] = None
    if os.path.exists(AUTO_FILE):
        try:
            prev = dt.date.fromisoformat(Path(AUTO_FILE).read_text(encoding="utf-8").strip())
        except Exception:
            prev = None
    if prev and (today - prev).days < 7:
        messagebox.showinfo("Автооновлення", "Менше 7 днів з минулого оновлення.")
        return
    pip_install_requirements()
    Path(AUTO_FILE).write_text(today.isoformat(), encoding="utf-8")

# ---------- Діагностика ----------
def _net_try(host: str, port: int, timeout: int = 3) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except Exception:
        return False


def _http_head(url: str, headers: Optional[Dict[str, str]] = None, timeout: int = 4) -> bool:
    try:
        import http.client
        import urllib.parse

        p = urllib.parse.urlparse(url)
        conn = http.client.HTTPSConnection(p.netloc, timeout=timeout)
        path = p.path or "/"
        if p.query:
            path += "?" + p.query
        conn.request("HEAD", path, headers=headers or {})
        resp = conn.getresponse()
        return 200 <= resp.status < 500
    except Exception:
        return False


def system_selfcheck() -> Tuple[bool, str]:
    ok_all = True
    out = []

    txt, ok = check_env_files_and_keys()
    out.append(("✅ " if ok else "❌ ") + txt)
    ok_all &= ok

    net_ok = any([_net_try("1.1.1.1", 443), _net_try("8.8.8.8", 443)])
    out.append(("✅ " if net_ok else "❌ ") + "Інтернет: порт 443")
    ok_all &= net_ok

    if net_ok:
        env = read_env_pairs()
        openai_head = _http_head(
            "https://api.openai.com/v1/models",
            headers={"Authorization": f"Bearer {env.get('OPENAI_API_KEY','')}"},
        )
        eleven_head = _http_head(
            "https://api.elevenlabs.io/v1/voices",
            headers={
                "xi-api-key": env.get("ELEVENLABS_API_KEY", env.get("ELEVEN_API_KEY", ""))
            },
        )
        out.append(("✅ " if openai_head else "❌ ") + "OpenAI endpoint")
        out.append(("✅ " if eleven_head else "❌ ") + "ElevenLabs endpoint")
        ok_all &= openai_head and eleven_head

    # пакети
    pkgs = ["requests", "openai", "elevenlabs", "websockets", "twitchio", "langdetect"]
    missing = []
    for m in pkgs:
        try:
            __import__(m)
        except Exception:
            missing.append(m)
    if missing:
        ok_all = False
        out.append("❌ Пакети відсутні: " + ", ".join(missing))
    else:
        out.append("✅ Пакети встановлені")

    return ok_all, "\n".join(out)


def twitch_diag() -> Tuple[bool, str]:
    env = read_env_pairs()
    token = getenv_alias(env, "TMI_TOKEN", "TWITCH_TOKEN", "OAUTH_TOKEN")
    nick  = getenv_alias(env, "TWITCH_BOT_USERNAME", "BOT_NICK", "TWITCH_NICK", "NICK")
    chan  = getenv_alias(env, "TWITCH_CHANNEL", "CHANNEL", "CHANNEL_NAME")
    errs = []
    if not token:
        errs.append("TMI_TOKEN/TWITCH_TOKEN відсутній")
    if token and not str(token).startswith("oauth:"):
        errs.append("TMI_TOKEN має починатись з 'oauth:'")
    if not nick:
        errs.append("TWITCH_BOT_USERNAME/BOT_NICK відсутній")
    if not chan:
        errs.append("TWITCH_CHANNEL/CHANNEL відсутній")
    if errs:
        return False, "❌ " + "\n❌ ".join(errs)

    try:
        s = socket.create_connection(("irc.chat.twitch.tv", 6667), timeout=7)
        s.sendall(f"PASS {token}\r\n".encode("utf-8"))
        s.sendall(f"NICK {nick}\r\n".encode("utf-8"))
        s.sendall(f"JOIN #{chan.lower()}\r\n".encode("utf-8"))
        s.settimeout(5)
        data = b""
        try:
            while True:
                ch = s.recv(4096)
                if not ch:
                    break
                data += ch
                if len(data) > 16384:
                    break
        except socket.timeout:
            pass
        finally:
            try:
                s.close()
            except Exception:
                pass
        text = data.decode(errors="ignore")
        if "Login authentication failed" in text or "Improperly formatted auth" in text:
            return False, "❌ Невдала автентифікація — перевір TMI_TOKEN."
        if any(x in text for x in ("Welcome, GLHF!", " 001 ", " 376 ", " 353 ")):
            return True, f"✅ IRC OK: Нік {nick}, канал #{chan.lower()}"
        return True, "ℹ️ Підключення відбулось, але відповідь неявна."
    except Exception as e:
        return False, f"❌ Помилка: {e}"

# ---------- UI ----------
class LauncherUI:
    def __init__(self) -> None:
        ensure_mem()
        self.root = Tk()
        self.root.title("GPTishka_UA — Launcher (modern)")
        self.root.configure(bg=COL_BG)

        # Верхній статус-бар
        top = Frame(self.root, bg=COL_PANEL, highlightbackground=COL_LINE, highlightthickness=1)
        top.pack(side=TOP, fill=X, padx=10, pady=10)
        self.status_lbl = Label(top, text="...", bg=COL_PANEL, fg=COL_TEXT, anchor="w")
        self.status_lbl.pack(side=LEFT, fill=X, expand=YES, padx=10, pady=8)

        # Ліва панель
        left = Frame(self.root, bg=COL_PANEL, highlightbackground=COL_LINE, highlightthickness=1)
        left.pack(side=LEFT, fill="y", padx=(10, 5), pady=(0, 10))

        # Права «консоль»
        right = Frame(self.root, bg=COL_PANEL, highlightbackground=COL_LINE, highlightthickness=1)
        right.pack(side=RIGHT, fill=BOTH, expand=YES, padx=(5, 10), pady=(0, 10))
        Label(right, text="cmd/лог", bg=COL_PANEL, fg=COL_MUTED).pack(anchor="w", padx=10, pady=(8, 0))
        self.console = Text(right, bg="#0e1116", fg=COL_TEXT, insertbackground=COL_TEXT, bd=0, state=DISABLED)
        self.console.pack(fill=BOTH, expand=YES, padx=10, pady=10)

        # Розділ «Скрипти бота»
        Label(left, text="Скрипти бота", bg=COL_PANEL, fg=COL_MUTED).pack(anchor="w", padx=10, pady=(8, 2))
        self.mkbtn(left, "▶ Twitch бот", self.ui_run_twitch, COL_TWITCH).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "▶ YouTube бот", self.ui_run_youtube, COL_YT).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "▶ Запустити обидва", self.ui_run_both, "#7c3aed").pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "🔊 Тест голосу", self.ui_run_voice_test, COL_TEST).pack(padx=10, pady=4, fill=X)

        # Нова кнопка самотесту
        self.btn_selftest = self.mkbtn(left, "🧪 Самотест перед стрімом", self.ui_run_selftest, COL_SELF)
        self.btn_selftest.pack(padx=10, pady=4, fill=X)

        # Лінія
        Frame(left, height=1, bg=COL_LINE).pack(fill=X, padx=10, pady=8)

        # Налаштування/діагностика
        Label(left, text="Налаштування", bg=COL_PANEL, fg=COL_MUTED).pack(anchor="w", padx=10, pady=(0, 2))
        self.mkbtn(left, "🔑 Перевірка ключів (.env)", self.ui_check_keys, COL_ORANGE).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "🔍 Twitch-діагностика", self.ui_twitch_diag, COL_NEUTRAL).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "🧩 Автогенерація .env", autogen_env, COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "🧠 Самодіагностика бота", self.ui_selfcheck, COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "⬇ Оновити залежності", pip_install_requirements, COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "🔁 Автооновлення", auto_update_weekly, COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self.mkbtn(left, "🧾 Відкрити .env", lambda: open_with_default_app(ENV), COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self.mkbtn(
            left,
            "⚙ Відкрити config.yaml",
            lambda: open_with_default_app(CFG),
            COL_GRAYBTN,
        ).pack(padx=10, pady=4, fill=X)

        # Перший статус + тікер метрик
        self.refresh_status()
        threading.Thread(target=self.metrics_loop, daemon=True).start()

        self.root.minsize(980, 560)
        self.root.mainloop()

    # ---------- helpers ----------
    def mkbtn(self, parent: Frame, text: str, cmd: Callable[[], None], color: str) -> Button:
        return Button(
            parent,
            text=text,
            command=lambda: (self.log(f"> {text}"), cmd()),
            relief="flat",
            bd=0,
            fg="white",
            bg=color,
            activebackground=color,
        )

    def log(self, msg: str) -> None:
        self.console.config(state=NORMAL)
        self.console.insert(END, msg + "\n")
        self.console.see(END)
        self.console.config(state=DISABLED)

    # --- UI дії ---
    def refresh_status(self) -> None:
        txt, ok = check_env_files_and_keys()
        self.status_lbl.config(text=txt, fg=("#8cff8c" if ok else "#ffd27a"))

    def ui_check_keys(self) -> None:
        env = read_env_pairs()
        lines = []
        for logical, aliases in REQUIRED_KEYS.items():
            val = None
            for a in aliases:
                if env.get(a):
                    val = env[a]
                    break
            mark = "✅" if val else "✖"
            if val and logical.endswith("_API_KEY"):
                shown = (val[:6] + "..." + val[-6:]) if len(val) > 12 else val
            elif val and logical in ("TMI_TOKEN",):
                shown = "oauth:********"
            else:
                shown = val or ""
            lines.append(f"{mark} {logical}: {shown}")
        messagebox.showinfo("Перевірка ключів", "\n".join(lines))
        self.log("Перевірка ключів виконана.")

    def ui_twitch_diag(self) -> None:
        ok, rep = twitch_diag()
        (messagebox.showinfo if ok else messagebox.showerror)("Twitch діагностика", rep)
        self.log("Twitch-діагностика: " + rep)

    def ui_selfcheck(self) -> None:
        ok, rep = system_selfcheck()
        (messagebox.showinfo if ok else messagebox.showerror)("Самодіагностика", rep)
        self.log("Самодіагностика:\n" + rep)

    # 🆕 Самотест: запускає selfcheck_bot.py і стрімить лог
    def ui_run_selftest(self) -> None:
        if not os.path.exists(SELFTEST_PY):
            messagebox.showerror("Самотест", f"Файл не знайдено:\n{SELFTEST_PY}")
            self.log("Самотест: файл не знайдено.")
            return

        self.btn_selftest.config(state=DISABLED)
        self.log("Старт самотесту… (selfcheck_bot.py)")

        def _run() -> None:
            try:
                proc = subprocess.Popen(
                    [sys.executable, SELFTEST_PY],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    bufsize=1,
                    universal_newlines=True,
                    encoding="utf-8",
                )
                assert proc.stdout is not None
                for line in proc.stdout:
                    self.log(line.rstrip("\n"))
                proc.wait()
                ok2 = proc.returncode == 0
                (messagebox.showinfo if ok2 else messagebox.showerror)(
                    "Самотест завершено",
                    ("✅ Все добре, можна їхати на стрім!" if ok2 else "⚠️ Є проблеми — переглянь лог праворуч."),
                )
                self.log(f"Самотест завершено. Код: {proc.returncode}")
            except Exception as e:
                messagebox.showerror("Самотест", f"Помилка запуску: {e}")
                self.log(f"Самотест: помилка запуску: {e}")
            finally:
                self.btn_selftest.config(state=NORMAL)

        threading.Thread(target=_run, daemon=True).start()

    # --- Метрики в статус-барі ---
    def metrics_loop(self) -> None:
        try:
            import psutil
        except Exception:
            psutil = None  # type: ignore[assignment]

        prev_net = None
        while True:
            try:
                cpu = mem = net_kbs = "N/A"
                if psutil:
                    cpu = f"{psutil.cpu_percent(interval=None):.0f}%"
                    mem = f"{psutil.virtual_memory().percent:.0f}%"
                    io = psutil.net_io_counters()
                    if prev_net is not None:
                        diff = (io.bytes_recv + io.bytes_sent) - prev_net
                        net_kbs = f"{diff/1024:.0f} kB/s"
                    prev_net = io.bytes_recv + io.bytes_sent
                txt, ok = check_env_files_and_keys()
                self.status_lbl.config(
                    text=f"CPU {cpu} | NET {net_kbs} | RAM {mem}  —  {txt}",
                    fg=("#8cff8c" if ok else "#ffd27a"),
                )
            except Exception:
                pass
            time.sleep(1)

    # --- запуск скриптів (із стрімом у консоль UI) ---
    def ui_run_twitch(self) -> None:
        threading.Thread(
            target=lambda: run_popen([sys.executable, TWITCH_PY], "Twitch", self.log),
            daemon=True,
        ).start()

    def ui_run_youtube(self) -> None:
        threading.Thread(
            target=lambda: run_popen([sys.executable, YOUTUBE_PY], "YouTube", self.log),
            daemon=True,
        ).start()

    def ui_run_both(self) -> None:
        self.ui_run_twitch()
        self.ui_run_youtube()

    def ui_run_voice_test(self) -> None:
        threading.Thread(
            target=lambda: run_popen([sys.executable, VOICE_TEST_PY], "Тест_голосу", self.log),
            daemon=True,
        ).start()


if __name__ == "__main__":
    LauncherUI()
