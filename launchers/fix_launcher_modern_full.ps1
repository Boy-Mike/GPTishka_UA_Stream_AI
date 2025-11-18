# fix_launcher_modern_full.ps1
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

$ts   = Get-Date -Format "yyyyMMdd_HHmmss"
$dest = Join-Path $here "launcher_modern.py"
$bak  = Join-Path $here ("backup_" + $ts)
New-Item -ItemType Directory -Force -Path $bak | Out-Null
if (Test-Path $dest) { Copy-Item $dest (Join-Path $bak "launcher_modern.py") -Force }

$py = @'
# -*- coding: utf-8 -*-
# GPTishka_UA — Launcher (modern, fixed)
import os, sys, time, socket, threading, subprocess, datetime
from tkinter import (Tk, Frame, Label, Button, Text, BOTH, LEFT, RIGHT, TOP, X, YES,
                     END, NORMAL, DISABLED, messagebox)

# ---------- Paths ----------
APP_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
USER_DIR = (os.path.dirname(sys.executable)
            if getattr(sys, "frozen", False)
            else os.path.dirname(os.path.abspath(__file__)))
def rpath(*p): return os.path.join(APP_DIR, *p)
def upath(*p): return os.path.join(USER_DIR, *p)

REQ = upath("requirements.txt")
ENV = upath(".env")
CFG = upath("config.yaml")
MEM_DIR = upath("memory")
AUTO_FILE = upath("last_update.txt")

TWITCH_PY    = rpath("main.py")
YOUTUBE_PY   = rpath("youtube_main.py")
VOICE_TEST_PY= rpath("voice_test.py")
SELFTEST_PY  = rpath("selfcheck_bot.py")

# ---------- Colors ----------
COL_BG     = "#121316"
COL_PANEL  = "#1b1e23"
COL_LINE   = "#2a2f37"
COL_TEXT   = "#eaecef"
COL_MUTED  = "#a7b0be"
COL_TWITCH = "#6441a5"
COL_YT     = "#111111"
COL_TEST   = "#12a150"
COL_ORANGE = "#f59e0b"
COL_NEUTRAL= "#2b7fff"
COL_GRAYBTN= "#2a2f37"
COL_SELF   = "#0ea5e9"

# ---------- Required keys ----------
REQUIRED_KEYS = {
    "OPENAI_API_KEY": ["OPENAI_API_KEY"],
    "ELEVEN_API_KEY": ["ELEVENLABS_API_KEY", "ELEVEN_API_KEY"],
    "VOICE_ID_UA": ["VOICE_ID_UA", "ELEVEN_VOICE_ID"],
    "VOICE_ID_EN": ["VOICE_ID_EN"],
    "TMI_TOKEN": ["TMI_TOKEN", "TWITCH_TOKEN", "OAUTH_TOKEN"],
    "BOT_NICK": ["BOT_NICK", "TWITCH_NICK", "NICK"],
    "CHANNEL": ["CHANNEL", "TWITCH_CHANNEL", "CHANNEL_NAME"],
    "YOUTUBE_API_KEY": ["YOUTUBE_API_KEY"],
}

# ---------- Console hook for child processes ----------
APPEND_FN = None
def append_to_console(text: str):
    global APPEND_FN
    if APPEND_FN:
        try:
            APPEND_FN(text)
        except Exception:
            pass

# ---------- Utils ----------
def ensure_mem(): os.makedirs(MEM_DIR, exist_ok=True)

def read_env_pairs():
    d = {}
    if not os.path.exists(ENV): return d
    with open(ENV, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s: continue
            k, v = s.split("=", 1)
            d[k.strip()] = v.strip()
    return d

def check_env_files_and_keys():
    missing_files = []
    if not os.path.exists(ENV): missing_files.append(".env")
    if not os.path.exists(CFG): missing_files.append("config.yaml")
    if missing_files:
        return ("⚠️ Відсутні файли: " + ", ".join(missing_files), False)

    env = read_env_pairs()
    missing_keys = []
    for logical, aliases in REQUIRED_KEYS.items():
        present = any((k in env and str(env[k]).strip() != "") for k in aliases)
        if not present: missing_keys.append(logical)
    if missing_keys:
        return ("⚠️ У .env відсутні значення: " + ", ".join(missing_keys), False)
    return ("✅ .env / config.yaml — OK", True)

def open_with_default_app(path):
    try: os.startfile(path)
    except Exception as e: messagebox.showerror("Відкрити файл", str(e))

def run_popen(cmd, title="run"):
    import pathlib
    logs = pathlib.Path("logs"); logs.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log = logs / f"{title}_{stamp}.log"

    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    creationflags = 0
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        creationflags = subprocess.CREATE_NO_WINDOW

    p = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env=env, creationflags=creationflags
    )
    with log.open("w", encoding="utf-8") as f:
        assert p.stdout
        for line in iter(p.stdout.readline, b""):
            text = line.decode("utf-8", "ignore").rstrip()
            append_to_console(text)
            f.write(text + "\n"); f.flush()
    code = p.wait()
    append_to_console(f"[exit {code}] → лог: {log}")

def pip_install_requirements():
    try:
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip", "wheel"], check=False)
        res = subprocess.run([sys.executable, "-m", "pip", "install", "-r", REQ], check=False)
        messagebox.showinfo("Залежності", ("Готово ✅" if res.returncode == 0 else "pip install завершився з помилкою."))
    except Exception as e:
        messagebox.showerror("Помилка pip", str(e))

def system_selfcheck():
    ok_all = True; out = []
    txt, ok = check_env_files_and_keys(); out.append(("✅ " if ok else "❌ ") + txt); ok_all &= ok
    # internet
    def _net_try(h,p):
        try:
            with socket.create_connection((h,p), timeout=3): return True
        except Exception: return False
    net_ok = any([_net_try("1.1.1.1", 443), _net_try("8.8.8.8", 443)])
    out.append(("✅ " if net_ok else "❌ ") + "Інтернет: порт 443"); ok_all &= net_ok
    # pkgs
    pkgs = ["requests", "openai", "elevenlabs", "twitchio", "langdetect", "psutil"]
    missing = []
    for m in pkgs:
        try: __import__(m)
        except Exception: missing.append(m)
    if missing:
        ok_all = False; out.append("❌ Пакети відсутні: " + ", ".join(missing))
    else:
        out.append("✅ Пакети встановлені")
    return ok_all, "\n".join(out)

def twitch_diag():
    env = read_env_pairs()
    token = env.get("TMI_TOKEN") or env.get("TWITCH_TOKEN") or env.get("OAUTH_TOKEN")
    nick  = env.get("BOT_NICK") or env.get("TWITCH_NICK") or env.get("NICK")
    chan  = env.get("CHANNEL") or env.get("TWITCH_CHANNEL") or env.get("CHANNEL_NAME")
    errs=[]
    if not token: errs.append("TMI_TOKEN відсутній")
    if token and not token.startswith("oauth:"): errs.append("TMI_TOKEN має починатись з 'oauth:'")
    if not nick: errs.append("BOT_NICK відсутній")
    if not chan: errs.append("CHANNEL відсутній")
    if errs: return False, "❌ " + "\n❌ ".join(errs)
    try:
        s = socket.create_connection(("irc.chat.twitch.tv", 6667), timeout=7)
        s.sendall(f"PASS {token}\r\n".encode("utf-8"))
        s.sendall(f"NICK {nick}\r\n".encode("utf-8"))
        s.sendall(f"JOIN #{chan.lower()}\r\n".encode("utf-8"))
        s.settimeout(5); data=b""
        try:
            while True:
                ch=s.recv(4096)
                if not ch: break
                data+=ch
                if len(data)>16384: break
        except socket.timeout: pass
        finally:
            try: s.close()
            except: pass
        text=data.decode(errors="ignore")
        if "Login authentication failed" in text or "Improperly formatted auth" in text:
            return False, "❌ Невдала автентифікація — перевір TMI_TOKEN."
        if any(x in text for x in ("Welcome, GLHF!", " 001 ", " 376 ", " 353 ")):
            return True, f"✅ IRC OK: Нік {nick}, канал #{chan.lower()}"
        return True, "ℹ️ Підключення відбулось, але відповідь неявна."
    except Exception as e:
        return False, f"❌ Помилка: {e}"

# ---------- Launchers ----------
def run_twitch():     run_popen([sys.executable, TWITCH_PY],    "Twitch")
def run_youtube():    run_popen([sys.executable, YOUTUBE_PY],   "YouTube")
def run_voice_test(): run_popen([sys.executable, VOICE_TEST_PY],"Тест_голосу")
def run_both():       (run_twitch(), run_youtube())

# ---------- UI ----------
class LauncherUI:
    def __init__(self):
        ensure_mem()
        self.root = Tk()
        self.root.title("GPTishka_UA — Launcher (modern)")
        self.root.configure(bg=COL_BG)

        # Top status
        top = Frame(self.root, bg=COL_PANEL, highlightbackground=COL_LINE, highlightthickness=1)
        top.pack(side=TOP, fill=X, padx=10, pady=10)
        self.status_lbl = Label(top, text="...", bg=COL_PANEL, fg=COL_TEXT, anchor="w")
        self.status_lbl.pack(side=LEFT, fill=X, expand=YES, padx=10, pady=8)

        # Left panel
        left = Frame(self.root, bg=COL_PANEL, highlightbackground=COL_LINE, highlightthickness=1)
        left.pack(side=LEFT, fill="y", padx=(10,5), pady=(0,10))

        # Right console
        right = Frame(self.root, bg=COL_PANEL, highlightbackground=COL_LINE, highlightthickness=1)
        right.pack(side=RIGHT, fill=BOTH, expand=YES, padx=(5,10), pady=(0,10))
        Label(right, text="cmd/лог", bg=COL_PANEL, fg=COL_MUTED).pack(anchor="w", padx=10, pady=(8,0))
        self.console = Text(right, bg="#0e1116", fg=COL_TEXT, insertbackground=COL_TEXT, bd=0)
        self.console.pack(fill=BOTH, expand=YES, padx=10, pady=10)

        # hook console for run_popen
        global APPEND_FN
        APPEND_FN = self._append_console

        # Section: scripts
        Label(left, text="Скрипти бота", bg=COL_PANEL, fg=COL_MUTED).pack(anchor="w", padx=10, pady=(8,2))
        self._mkbtn(left, "▶ Twitch бот",   run_twitch,   COL_TWITCH).pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "▶ YouTube бот",  run_youtube,  COL_YT).pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "▶ Запустити обидва", run_both,"#7c3aed").pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "🔊 Тест голосу", run_voice_test, COL_TEST).pack(padx=10, pady=4, fill=X)

        # Selftest button
        self.btn_selftest = self._mkbtn(left, "🧪 Самотест перед стрімом", self.ui_run_selftest, COL_SELF)
        self.btn_selftest.pack(padx=10, pady=4, fill=X)

        Frame(left, height=1, bg=COL_LINE).pack(fill=X, padx=10, pady=8)

        # Settings / diagnostics
        Label(left, text="Налаштування", bg=COL_PANEL, fg=COL_MUTED).pack(anchor="w", padx=10, pady=(0,2))
        self._mkbtn(left, "🔑 Перевірка ключів (.env)", self.ui_check_keys, COL_ORANGE).pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "🔍 Twitch-діагностика",      self.ui_twitch_diag, COL_NEUTRAL).pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "🧠 Самодіагностика бота",    self.ui_selfcheck, COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "⬇ Оновити залежності",       pip_install_requirements, COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "🧾 Відкрити .env",           lambda: open_with_default_app(ENV), COL_GRAYBTN).pack(padx=10, pady=4, fill=X)
        self._mkbtn(left, "⚙ Відкрити config.yaml",    lambda: open_with_default_app(CFG), COL_GRAYBTN).pack(padx=10, pady=4, fill=X)

        # first tick + metrics thread
        self.refresh_status()
        threading.Thread(target=self.metrics_loop, daemon=True).start()
        self.root.minsize(980, 560)
        self.root.mainloop()

    # --- helpers ---
    def _mkbtn(self, parent, text, cmd, color):
        return Button(parent, text=text,
                      command=lambda: (self.log(f"> {text}"), cmd()),
                      relief="flat", bd=0, fg="white",
                      bg=color, activebackground=color)

    def _append_console(self, msg: str):
        self.console.config(state=NORMAL)
        self.console.insert(END, msg + "\n")
        self.console.see(END)
        self.console.config(state=DISABLED)

    def log(self, msg: str): self._append_console(msg)

    # --- UI actions ---
    def refresh_status(self):
        txt, ok = check_env_files_and_keys()
        self.status_lbl.config(text=txt, fg=("#8cff8c" if ok else "#ffd27a"))

    def ui_check_keys(self):
        env = read_env_pairs(); lines=[]
        for logical, aliases in REQUIRED_KEYS.items():
            val=None
            for a in aliases:
                if env.get(a): val=env[a]; break
            mark="✅" if val else "✖"
            if val and logical.endswith("_API_KEY"):
                shown = (val[:6]+"..."+val[-6:]) if len(val)>12 else val
            elif val and logical in ("TMI_TOKEN",):
                shown = "oauth:********"
            else:
                shown = val or ""
            lines.append(f"{mark} {logical}: {shown}")
        messagebox.showinfo("Перевірка ключів", "\n".join(lines))
        self.log("Перевірка ключів виконана.")

    def ui_twitch_diag(self):
        ok, rep = twitch_diag()
        (messagebox.showinfo if ok else messagebox.showerror)("Twitch діагностика", rep)
        self.log("Twitch-діагностика: " + rep)

    def ui_selfcheck(self):
        ok, rep = system_selfcheck()
        (messagebox.showinfo if ok else messagebox.showerror)("Самодіагностика", rep)
        self.log("Самодіагностика:\n" + rep)

    def ui_run_selftest(self):
        if not os.path.exists(SELFTEST_PY):
            messagebox.showerror("Самотест", f"Файл не знайдено:\n{SELFTEST_PY}")
            self.log("Самотест: файл не знайдено.")
            return
        self.btn_selftest.config(state=DISABLED)
        self.log("Старт самотесту… (selfcheck_bot.py)")
        def _run():
            try:
                p = subprocess.Popen([sys.executable, SELFTEST_PY],
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     bufsize=1, universal_newlines=True, encoding="utf-8")
                for line in p.stdout: self.log(line.rstrip("\n"))
                p.wait(); ok = (p.returncode==0)
                (messagebox.showinfo if ok else messagebox.showerror)(
                    "Самотест завершено",
                    "✅ Все добре, можна їхати на стрім!" if ok else "⚠️ Є проблеми — переглянь лог праворуч.")
                self.log(f"Самотест завершено. Код: {p.returncode}")
            except Exception as e:
                messagebox.showerror("Самотест", f"Помилка запуску: {e}")
                self.log(f"Самотест: помилка запуску: {e}")
            finally:
                self.btn_selftest.config(state=DISABLED if 'ok' in locals() and ok else NORMAL)
        threading.Thread(target=_run, daemon=True).start()

    def metrics_loop(self):
        try:
            import psutil
        except Exception:
            psutil=None
        prev=None
        while True:
            try:
                cpu=mem=net="N/A"
                if psutil:
                    cpu=f"{psutil.cpu_percent(interval=None):.0f}%"
                    mem=f"{psutil.virtual_memory().percent:.0f}%"
                    io=psutil.net_io_counters()
                    if prev:
                        diff=(io.bytes_recv+io.bytes_sent)-prev
                        net=f"{diff/1024:.0f} kB/s"
                    prev=(io.bytes_recv+io.bytes_sent)
                txt, ok = check_env_files_and_keys()
                self.status_lbl.config(text=f"CPU {cpu} | NET {net} | RAM {mem}  —  {txt}",
                                       fg=("#8cff8c" if ok else "#ffd27a"))
            except Exception:
                pass
            time.sleep(1)

if __name__ == "__main__":
    LauncherUI()
'@

Set-Content -Path $dest -Value $py -Encoding UTF8
Write-Host "✅ launcher_modern.py rewritten. Backup saved to $bak"
