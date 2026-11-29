import os
import time
from config import Config


class FatalError(Exception):
    pass


URLS = {
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
}
KEYS = {"groq": "GROQ_API_KEY", "openrouter": "OPENROUTER_API_KEY"}
MODELS = {"groq": "llama-3.3-70b-versatile", "openrouter": "qwen/qwen3-coder:free"}


def _openai_style(provider, prompt, cfg, log):
    import requests

    key = os.getenv(KEYS[provider], "")
    if not key:
        raise FatalError(f"{KEYS[provider]} సెట్ చేయలేదు.")
    model = os.getenv("MODEL") or MODELS[provider]
    messages = []
    if cfg.system_prompt:
        messages.append({"role": "system", "content": cfg.system_prompt})
    messages.append({"role": "user", "content": prompt})
    body = {"model": model, "messages": messages, "max_tokens": cfg.max_tokens}

    attempt = 0
    limit_waits = 0
    while True:
        try:
            r = requests.post(URLS[provider], json=body,
                              headers={"Authorization": f"Bearer {key}"}, timeout=120)
        except requests.exceptions.RequestException:
            attempt += 1
            if attempt > cfg.max_retries:
                raise
            wait = min(2 ** attempt * 2, 120)
            log(f"   ⚠️ నెట్‌వర్క్ ఎర్రర్. {wait}s తర్వాత రీట్రై {attempt}/{cfg.max_retries}")
            time.sleep(wait)
            continue

        if r.status_code == 200:
            try:
                return r.json()["choices"][0]["message"]["content"] or ""
            except (KeyError, IndexError, TypeError):
                raise RuntimeError(f"జవాబు రాలేదు: {r.text[:200]}")

        if r.status_code == 429:
            limit_waits += 1
            if limit_waits > 10:
                raise FatalError("ఫ్రీ లిమిట్ అయిపోయింది. కాసేపటి తర్వాత మళ్ళీ రన్ చేయి, మిగతావి కొనసాగుతాయి.")
            try:
                wait = min(max(float(r.headers.get("retry-after", 60)), 1), 300)
            except ValueError:
                wait = 60
            log(f"   ⏳ ఫ్రీ లిమిట్ వచ్చింది. {int(wait)} సెకన్లు ఆగుతా... ({limit_waits}/10)")
            time.sleep(wait)
            continue

        if r.status_code >= 500:
            attempt += 1
            if attempt > cfg.max_retries:
                raise RuntimeError(f"సర్వర్ ఎర్రర్ {r.status_code}")
            time.sleep(min(2 ** attempt * 2, 120))
            continue

        if r.status_code in (401, 403, 404):
            raise FatalError(f"కీ లేదా మోడల్ పేరు సమస్య ({r.status_code}): {r.text[:200]}")
        raise RuntimeError(f"ఎర్రర్ {r.status_code}: {r.text[:200]}")


def _claude(prompt, cfg, log):
    import anthropic

    if not cfg.api_key:
        raise FatalError("ANTHROPIC_API_KEY సెట్ చేయలేదు.")
    client = anthropic.Anthropic(api_key=cfg.api_key, max_retries=0)
    attempt = 0
    while True:
        try:
            kwargs = dict(model=cfg.model, max_tokens=cfg.max_tokens,
                          messages=[{"role": "user", "content": prompt}])
            if cfg.system_prompt:
                kwargs["system"] = cfg.system_prompt
            resp = client.messages.create(**kwargs)
            return "".join(b.text for b in resp.content if b.type == "text")
        except anthropic.AuthenticationError as e:
            raise FatalError(f"API key చెల్లదు: {e}")
        except anthropic.RateLimitError as e:
            wait = 60.0
            try:
                wait = float(e.response.headers.get("retry-after", 60))
            except Exception:
                pass
            wait = min(max(wait, 1), 3600)
            log(f"   ⏳ లిమిట్ వచ్చింది. {int(wait)} సెకన్లు ఆగుతా...")
            time.sleep(wait)
        except (anthropic.APIConnectionError, anthropic.InternalServerError):
            attempt += 1
            if attempt > cfg.max_retries:
                raise
            time.sleep(min(2 ** attempt * 2, 120))


def run_prompt(prompt: str, cfg: Config, log=print) -> str:
    if cfg.dry_run:
        return f"[DRY RUN] ఇది టెస్ట్ అవుట్‌పుట్. ప్రాంప్ట్: {prompt[:80]}"
    provider = os.getenv("PROVIDER", "claude").lower()
    if provider in URLS:
        return _openai_style(provider, prompt, cfg, log)
    return _claude(prompt, cfg, log)
