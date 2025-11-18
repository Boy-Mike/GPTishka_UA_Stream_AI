# coding: utf-8
"""
Project Tidy & Diagnostics for GPTishka_UA_Stream_AI

Запуск:
  python project_tidy.py            # dry-run (план) + діагностика
  python project_tidy.py --apply    # виконати прибирання + діагностика
Опції:
  --no-tidy        тільки діагностика (без прибирання)
  --no-diag        тільки прибирання (без діагностики)
"""

from __future__ import annotations

import argparse
import re
import shutil
import socket
import sys
import time
from pathlib import Path

# ------------------ НАЛАШТУВАННЯ ------------------
EXPECTED_DIRS = {"dist", "memory"}
TRASH_GLOBS = [
    "**/__pycache__",
    "**/*.pyc",
    "**/*.pyo",
    "**/*.tmp",
    "**/*.log",
    "**/.DS_Store",
    "**/Thumbs.db",
]
# обов’язкові ключі в .env
REQUIRED_ENV = [
    "OPENAI_API_KEY",
    # один із двох нижче повинен існувати
    # ("ELEVEN_API_KEY" або "ELEVENLABS_API_KEY")
    "VOICE_ID_UA",
    "VOICE_ID_EN",
    "TMI_TOKEN",
    "BOT_NICK",
    "CHANNEL",
]
OPTIONAL_ENV = [
    "ELEVEN_API_KEY",
    "ELEVENLABS_API_KEY",
    "YOUTUBE_API_KEY",
    "OBS_WEBSOCKET_URL",
    "OBS_WEBSOCKET_PASSWORD",
]
OPENAI_HOST = ("api.openai.com", 443)
ELEVEN_HOST = ("api.elevenlabs.io", 443)
# ---------------------------------------------------


def info(msg):
    print("•", msg)


def ok(msg):
    print("✅", msg)


def warn(msg):
    print("⚠️ ", msg)


def err(msg):
    print("❌", msg)


def detect_root(start: Path) -> Path:
    cur = start.resolve()
    for _ in range(6):
        if (cur / ".env").exists() or (cur / "config.yaml").exists():
            return cur
        parent = cur.parent
        if parent == cur:
            break
        cur = parent
    return start.resolve()


def is_under_dist_memory(p: Path) -> bool:
    p = p.resolve()
    return any(part == "memory" for part in p.parts) and "dist" in p.parts


def safe_move(src: Path, dst: Path, actions, apply=False):
    if not src.exists():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        ts = time.strftime("%Y%m%d-%H%M%S")
        bak = dst.with_suffix(dst.suffix + f".bak.{ts}")
        actions.append(("backup", dst, bak))
        if apply:
            shutil.move(str(dst), str(bak))
    actions.append(("move", src, dst))
    if apply:
        shutil.move(str(src), str(dst))


def safe_delete(path: Path, actions, apply=False):
    if not path.exists():
        return
    actions.append(("delete", path))
    if not apply:
        return
    try:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)
    except Exception:
        pass


def tidy_plan(root: Path):
    actions = []
    dist = root / "dist"
    mem = root / "memory"
    dist.mkdir(exist_ok=True)
    mem.mkdir(exist_ok=True)

    # 1) Якщо є dist/memory з .exe — перенести .exe в dist/, сам dist/memory прибрати
    dm = dist / "memory"
    if dm.exists():
        for p in dm.rglob("*.exe"):
            safe_move(p, dist / p.name, actions)
        # якщо порожня — видалити
        try:
            if not any(dm.iterdir()):
                safe_delete(dm, actions)
        except Exception:
            pass

    # 2) Будь-які .exe в КОРЕНІ (окрім основних) → dist/
    for p in root.iterdir():
        if p.is_file() and p.suffix.lower() == ".exe":
            if p.name not in {"launcher_v2.exe", "GPTishka_Launcher.exe"}:
                safe_move(p, dist / p.name, actions)

    # 3) Сміття
    for pattern in TRASH_GLOBS:
        for p in root.glob(pattern):
            safe_delete(p, actions)

    # 4) Заборонені .exe всередині memory → видалити
    for p in mem.rglob("*.exe"):
        safe_delete(p, actions)

    # 5) Порожні теки (крім очікуваних та .venv) — видалити
    for sub in root.iterdir():
        if sub.is_dir() and sub.name not in EXPECTED_DIRS and sub.name != ".venv":
            if sub.name.lower() in {".git", ".idea", ".vscode"}:
                continue
            try:
                if not any(sub.iterdir()):
                    safe_delete(sub, actions)
            except Exception:
                pass

    return actions


def print_plan(actions):
    if not actions:
        ok("Прибирати нічого — і так чисто.")
        return
    info("План прибирання:")
    for kind, *rest in actions:
        if kind == "move":
            src, dst = rest
            print(f"  ↪ MOVE  {src}  →  {dst}")
        elif kind == "backup":
            src, bak = rest
            print(f"  ↪ BACKUP {src} → {bak}")
        elif kind == "delete":
            path = rest[0]
            print(f"  ↯ DELETE {path}")


def apply_plan(actions):
    moves = backups = deletes = 0
    for kind, *_ in actions:
        if kind == "move":
            moves += 1
        elif kind == "backup":
            backups += 1
        elif kind == "delete":
            deletes += 1
    ok(f"Виконано: move={moves}, backup={backups}, delete={deletes}")


# ----------- ДІАГНОСТИКА -----------
def load_env_dict(env_path: Path) -> dict:
    data = {}
    if not env_path.exists():
        return data
    for line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip().strip('"').strip("'")
        data[k.strip()] = v
    return data


def test_tcp(host_port, timeout=3.0) -> bool:
    try:
        with socket.create_connection(host_port, timeout=timeout):
            return True
    except Exception:
        return False


def try_import(modname: str) -> tuple[bool, str]:
    try:
        __import__(modname)
        return True, ""
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


def print_kv_status(name: str, ok_bool: bool, detail: str = ""):
    if ok_bool:
        ok(f"{name}")
    else:
        if detail:
            err(f"{name} — {detail}")
        else:
            err(f"{name}")


def diagnostics(root: Path, apply_created_templates: bool = False):
    print("\n===== ДІАГНОСТИКА =====")
    exe_here = Path(sys.argv[0]).resolve()
    print(f"Поточний виконуваний файл: {exe_here}")
    print(f"Корінь проєкту:           {root}")

    if is_under_dist_memory(exe_here):
        warn("Запущено з dist\\memory — так не треба. Користуйся dist\\launcher_v2.exe")

    # 1) Перевірка наявності файлів
    env_path = root / ".env"
    cfg_path = root / "config.yaml"
    print()
    print_kv_status(".env існує", env_path.exists(), "не знайдено у корені")
    print_kv_status("config.yaml існує", cfg_path.exists(), "не знайдено у корені")

    # 2) Перевірка ключів .env
    env = load_env_dict(env_path)
    missing = []
    # особливе правило: має бути ELEVEN_API_KEY або ELEVENLABS_API_KEY
    has_eleven = bool(env.get("ELEVEN_API_KEY") or env.get("ELEVENLABS_API_KEY"))

    for k in REQUIRED_ENV:
        if k in ("ELEVEN_API_KEY", "ELEVENLABS_API_KEY"):
            continue
        if not env.get(k):
            missing.append(k)
    if not has_eleven:
        missing.append("ELEVEN_API_KEY/ELEVENLABS_API_KEY")

    # прості sanity-перевірки форматів
    fmt_issues = []
    if env.get("OPENAI_API_KEY") and not re.match(
        r"^sk-[A-Za-z0-9]{10,}", env["OPENAI_API_KEY"]
    ):
        fmt_issues.append(
            "OPENAI_API_KEY виглядає підозріло (формат не схожий на sk-...)"
        )
    elekey = env.get("ELEVEN_API_KEY") or env.get("ELEVENLABS_API_KEY")
    if elekey and not re.match(r"^(eleven_|sk-)[A-Za-z0-9]{6,}", elekey):
        fmt_issues.append("ElevenLabs KEY виглядає підозріло")
    if env.get("TMI_TOKEN") and not env["TMI_TOKEN"].lower().startswith("oauth:"):
        fmt_issues.append("TMI_TOKEN має починатися з 'oauth:'")

    if missing:
        err("В .env бракує: " + ", ".join(missing))
    else:
        ok("Усі обов’язкові ключі в .env присутні")

    for s in fmt_issues:
        warn(s)

    # 3) Інтернет-доступ (443)
    print()
    oa = test_tcp(OPENAI_HOST)
    el = test_tcp(ELEVEN_HOST)
    print_kv_status(
        "Доступ до api.openai.com:443", oa, "немає TCP з’єднання (порт 443)"
    )
    print_kv_status(
        "Доступ до api.elevenlabs.io:443", el, "немає TCP з’єднання (порт 443)"
    )

    # 4) Python-пакети
    print()
    pkgs = [
        "openai",
        "elevenlabs",
        "twitchio",
        "requests",
        "websockets",
        "langdetect",
    ]
    # simpleaudio не обов’язковий (будівельні тулзи потрібні). Позначимо як optional.
    opt_pkgs = ["simpleaudio"]
    missing_pkgs = []
    for m in pkgs:
        ok_, detail = try_import(m)
        print_kv_status(f"import {m}", ok_, detail if not ok_ else "")
        if not ok_:
            missing_pkgs.append(m)
    for m in opt_pkgs:
        ok_, detail = try_import(m)
        if ok_:
            ok(f"import {m} (optional)")
        else:
            warn(
                f"{m} (optional) — {detail}. Якщо ElevenLabs.play не звучить, встанови: "
                "pip install simpleaudio (потрібен MSVC Build Tools)."
            )

    # 5) Підсумок + поради
    print("\n----- Підсумок -----")
    problems = []
    if not env_path.exists():
        problems.append("Немає .env у корені")
    if not cfg_path.exists():
        problems.append("Немає config.yaml у корені")
    if missing:
        problems.append("Неповний .env (див. список вище)")
    if not oa:
        problems.append("Немає доступу до OpenAI:443")
    if not el:
        problems.append("Немає доступу до ElevenLabs:443")
    if problems:
        for p in problems:
            err(p)
        warn("Виправи вище й перезапусти.")
    else:
        ok("Діагностика пройдена. Все виглядає добре ✅")

    # 6) Необов’язково: створити ШАБЛОНИ, якщо їх нема (лише коли --apply)
    if apply_created_templates:
        created = []
        if not (root / ".env.example").exists():
            (root / ".env.example").write_text(
                "OPENAI_API_KEY=sk-...\n"
                "ELEVEN_API_KEY=eleven_...\n"
                "# або ELEVENLABS_API_KEY=...\n"
                "VOICE_ID_UA=\n"
                "VOICE_ID_EN=\n"
                "TMI_TOKEN=oauth:...\n"
                "BOT_NICK=\n"
                "CHANNEL=\n",
                encoding="utf-8",
            )
            created.append(".env.example")
        if not (root / "config.example.yaml").exists():
            (root / "config.example.yaml").write_text(
                "audio:\n"
                "  output_name: 'Głośniki (Realtek(R) Audio)'\n"
                "  output_device_index: null  # або число\n"
                "obs:\n"
                "  websocket_url: 'ws://127.0.0.1:4455'\n"
                "  websocket_password: ''\n"
                "bot:\n"
                "  lang_default: 'uk'\n",
                encoding="utf-8",
            )
            created.append("config.example.yaml")
        if created:
            ok("Створено шаблони: " + ", ".join(created))
        else:
            info("Шаблони вже існують, нічого не створював.")


def main():
    ap = argparse.ArgumentParser(description="Tidy + Diagnostics")
    ap.add_argument("--apply", action="store_true", help="застосувати прибирання")
    ap.add_argument("--no-tidy", action="store_true", help="пропустити прибирання")
    ap.add_argument("--no-diag", action="store_true", help="пропустити діагностику")
    args = ap.parse_args()

    script_dir = Path(__file__).parent
    root = detect_root(script_dir)

    # TIDY
    if not args.no_tidy:
        print("===== ПРИБИРАННЯ =====")
        plan = tidy_plan(root)
        print_plan(plan)
        if args.apply:
            # Виконати реально
            # перерахувати та виконати з apply=True
            # (щоб не дублювати логіку, просто повторимо операції вручну)
            dist = root / "dist"
            mem = root / "memory"
            dist.mkdir(exist_ok=True)
            mem.mkdir(exist_ok=True)
            actions_apply = []

            # dist/memory → dist
            dm = dist / "memory"
            if dm.exists():
                for p in dm.rglob("*.exe"):
                    safe_move(p, dist / p.name, actions_apply, apply=True)
                try:
                    if not any(dm.iterdir()):
                        safe_delete(dm, actions_apply, apply=True)
                except Exception:
                    pass

            # root .exe → dist
            for p in root.iterdir():
                if p.is_file() and p.suffix.lower() == ".exe":
                    if p.name not in {"launcher_v2.exe", "GPTishka_Launcher.exe"}:
                        safe_move(p, dist / p.name, actions_apply, apply=True)

            # сміття
            for pattern in TRASH_GLOBS:
                for p in root.glob(pattern):
                    safe_delete(p, actions_apply, apply=True)

            # exe у memory видалити
            for p in mem.rglob("*.exe"):
                safe_delete(p, actions_apply, apply=True)

            apply_plan(actions_apply)
        else:
            warn("Це dry-run. Додай --apply, щоб виконати прибирання.")

    # DIAG
    if not args.no_diag:
        diagnostics(root, apply_created_templates=args.apply)


if __name__ == "__main__":
    main()
