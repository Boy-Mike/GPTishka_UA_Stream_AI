import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Папки, які створюємо
FOLDERS = {
    "modules": BASE_DIR / "modules",
    "launchers": BASE_DIR / "launchers",
    "assets": BASE_DIR / "assets",
    "archives": BASE_DIR / "archives",
}

for p in FOLDERS.values():
    p.mkdir(exist_ok=True)

def move(name: str, target: str):
    src = BASE_DIR / name
    dst_folder = FOLDERS[target]
    if src.exists():
        dst = dst_folder / src.name
        print(f"Переношу: {src.name} -> {target}/")
        shutil.move(str(src), str(dst))
    else:
        print(f"[! ] Не знайдено: {name}")

# ---------- 1. ПЕРЕНОСИМО PY-МОДУЛІ У modules/ ----------
MODULE_FILES = [
    "ai_tts.py",
    "auth_twitch.py",
    "diagnostics_gptishka_stream_ai.py",
    "logger_setup.py",
    "memory_store.py",
    "project_tidy.py",
    "twitch_digg.py",
    "voice_test.py",
    "config.yaml",
]

for f in MODULE_FILES:
    move(f, "modules")

# ---------- 2. ПЕРЕНОСИМО ЛАУНЧЕРИ У launchers/ ----------
LAUNCHER_FILES = [
    "install_all.bat",
    "run_in_venv.bat",
    "Start_All_GPTishka.bat",
    "Start_GPTishka_UA.bat",
    "Start_GPTishka_UA_Fix.bat",
    "Start_Launcher.bat",
    "Twitch_bot.bat",
    "YouTube_bot.bat",
    "voice_test.bat",
    "start_all_gptishka.txt",
    "add_git_push_button.ps1",
    "cleanup_v2.ps1",
    "push_to_github.ps1",
    "fix_launcher_modern_full.ps1",
]

for f in LAUNCHER_FILES:
    move(f, "launchers")

# ---------- 3. ПЕРЕНОСИМО АСЕТИ У assets/ ----------
ASSET_FILES = [
    "voice_test.mp3",
    "voice_test.wav",
    "gptishka.ico",
]

for f in ASSET_FILES:
    move(f, "assets")

# ---------- 4. ПЕРЕНОСИМО АРХІВНІ ПАПКИ У archives/ ----------
for item in BASE_DIR.iterdir():
    if item.is_dir() and item.name.startswith("archive_"):
        dst = FOLDERS["archives"] / item.name
        print(f"Переношу папку: {item.name} -> archives/")
        shutil.move(str(item), str(dst))

print("\n✅ Організація завершена. Перевір структуру папок.")
