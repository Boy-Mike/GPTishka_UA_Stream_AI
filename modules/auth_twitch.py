from pathlib import Path
import os, requests, sys
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().with_name(".env")
load_dotenv(dotenv_path=ENV_PATH)

def _load(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()

def _write_env_kv(key: str, value: str) -> None:
    lines = []
    if ENV_PATH.exists():
        for raw in ENV_PATH.read_text(encoding="utf-8").splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                lines.append(raw); continue
            k = raw.split("=", 1)[0].strip()
            if k == key:  # пропускаємо старе значення
                continue
            lines.append(raw)
    lines.append(f"{key}={value}")
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

def validate_access_token(oauth_token: str) -> bool:
    if not oauth_token.startswith("oauth:"):
        return False
    raw = oauth_token.split("oauth:", 1)[1]
    r = requests.get(
        "https://id.twitch.tv/oauth2/validate",
        headers={"Authorization": f"OAuth {raw}"},
        timeout=8,
    )
    return r.status_code == 200

def refresh_access_token(refresh_token: str, client_id: str, client_secret: str) -> tuple[str, str]:
    url = "https://id.twitch.tv/oauth2/token"
    data = {
        "grant_type": "refresh_token",
        "refresh_token": refresh_token,
        "client_id": client_id,
        "client_secret": client_secret,
    }
    r = requests.post(url, data=data, timeout=12)
    r.raise_for_status()
    js = r.json()
    new_token = "oauth:" + js["access_token"]
    new_refresh = js.get("refresh_token", refresh_token)
    return new_token, new_refresh

def ensure_twitch_access_token() -> str:
    token = (_load("TWITCH_TOKEN") or _load("TMI_TOKEN"))
    if token and validate_access_token(token):
        print("[Twitch] Уже валідний токен, все ОК.")
        return token

    refresh = _load("REFRESH_TOKEN")
    client_id = _load("CLIENT_ID")
    client_secret = _load("CLIENT_SECRET")

    if not (refresh and client_id and client_secret):
        raise RuntimeError("Немає валідного TWITCH_TOKEN і параметрів для автооновлення (REFRESH_TOKEN/CLIENT_ID/CLIENT_SECRET).")

    print("[Twitch] Токен невалідний/порожній → оновлюю через refresh…")
    new_token, new_refresh = refresh_access_token(refresh, client_id, client_secret)
    _write_env_kv("TWITCH_TOKEN", new_token)
    _write_env_kv("TMI_TOKEN", new_token)          # алиас для старих назв
    if new_refresh and new_refresh != refresh:
        _write_env_kv("REFRESH_TOKEN", new_refresh)

    if validate_access_token(new_token):
        print("[Twitch] Оновлено і перевірено: OK. Збережено у .env (TWITCH_TOKEN/TMI_TOKEN).")
        return new_token
    raise RuntimeError("Оновив токен, але валідація не пройшла. Перевір .env і інтернет.")

if __name__ == "__main__":
    try:
        tok = ensure_twitch_access_token()
        print("[Twitch] Готово →", tok[:24] + "…")
        raise SystemExit(0)
    except Exception as e:
        print("[Twitch][ERROR]", e)
        raise SystemExit(1)
