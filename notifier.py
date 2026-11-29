"""ఫోన్‌కి నోటిఫికేషన్లు: ntfy (అకౌంట్ అక్కర్లేదు) లేదా Telegram. సెట్టింగ్స్ లేకపోతే ఏమీ చేయదు, ఎప్పుడూ క్రాష్ చేయదు."""
import os


def _ntfy_url():
    topic = os.getenv("NTFY_TOPIC", "").strip()
    if not topic:
        return ""
    server = os.getenv("NTFY_SERVER", "https://ntfy.sh").rstrip("/")
    return f"{server}/{topic}"


def _tg():
    return os.getenv("TELEGRAM_BOT_TOKEN", ""), os.getenv("TELEGRAM_CHAT_ID", "")


def enabled() -> bool:
    token, chat = _tg()
    return bool(_ntfy_url() or (token and chat))


def _warn(what, e):
    print(f"   ⚠️ {what} ఎర్రర్: {type(e).__name__}")


def send(text: str) -> bool:
    ok = False
    url = _ntfy_url()
    if url:
        try:
            import requests

            r = requests.post(url, data=text[:3900].encode("utf-8"),
                              headers={"Title": "Prompt Runner"}, timeout=30)
            ok = r.status_code == 200 or ok
            if r.status_code != 200:
                print(f"   ⚠️ ntfy మెసేజ్ వెళ్ళలేదు ({r.status_code})")
        except Exception as e:
            _warn("ntfy", e)
    token, chat = _tg()
    if token and chat:
        try:
            import requests

            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                              data={"chat_id": chat, "text": text[:4000]}, timeout=30)
            ok = r.status_code == 200 or ok
        except Exception as e:
            _warn("Telegram", e)
    return ok


def send_file(path: str, caption: str = "") -> bool:
    if not path or not os.path.exists(path):
        return False
    ok = False
    url = _ntfy_url()
    if url:
        try:
            import requests

            with open(path, "rb") as f:
                r = requests.put(url, data=f,
                                 headers={"Filename": os.path.basename(path), "Title": "Prompt Runner result"},
                                 timeout=60)
            ok = r.status_code == 200 or ok
            if r.status_code != 200:
                print(f"   ⚠️ ntfy ఫైల్ వెళ్ళలేదు ({r.status_code})")
        except Exception as e:
            _warn("ntfy ఫైల్", e)
    token, chat = _tg()
    if token and chat:
        try:
            import requests

            with open(path, "rb") as f:
                r = requests.post(f"https://api.telegram.org/bot{token}/sendDocument",
                                  data={"chat_id": chat, "caption": caption[:900]},
                                  files={"document": f}, timeout=60)
            ok = r.status_code == 200 or ok
        except Exception as e:
            _warn("Telegram ఫైల్", e)
    return ok
