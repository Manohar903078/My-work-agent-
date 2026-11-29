"""మోడల్ కాల్ + ఎర్రర్/లిమిట్ హ్యాండ్లింగ్. క్రాష్ అవ్వకుండా ఆగి, మళ్ళీ ప్రయత్నిస్తుంది."""
import time
from config import Config


class FatalError(Exception):
    """API key తప్పు వంటి సమస్యలు: మొత్తం రన్ ఆపాలి."""


def run_prompt(prompt: str, cfg: Config, log=print) -> str:
    if cfg.dry_run:
        return f"[DRY RUN] ఇది టెస్ట్ అవుట్‌పుట్. ప్రాంప్ట్: {prompt[:80]}"

    import anthropic

    if not cfg.api_key:
        raise FatalError("ANTHROPIC_API_KEY సెట్ చేయలేదు.")

    client = anthropic.Anthropic(api_key=cfg.api_key, max_retries=0)
    attempt = 0
    while True:
        try:
            kwargs = dict(
                model=cfg.model,
                max_tokens=cfg.max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )
            if cfg.system_prompt:
                kwargs["system"] = cfg.system_prompt
            resp = client.messages.create(**kwargs)
            return "".join(b.text for b in resp.content if b.type == "text")

        except anthropic.AuthenticationError as e:
            raise FatalError(f"API key చెల్లదు: {e}")

        except anthropic.RateLimitError as e:
            # లిమిట్ వస్తే ఆగి, రీసెట్ అయ్యాక కొనసాగుతుంది (ప్రయత్నాల లెక్కలో లెక్కించం)
            wait = 60.0
            try:
                wait = float(e.response.headers.get("retry-after", 60))
            except Exception:
                pass
            wait = min(max(wait, 1), 3600)
            log(f"   ⏳ లిమిట్ వచ్చింది. {int(wait)} సెకన్లు ఆగి కొనసాగిస్తా...")
            time.sleep(wait)

        except (anthropic.APIConnectionError, anthropic.InternalServerError) as e:
            attempt += 1
            if attempt > cfg.max_retries:
                raise
            wait = min(2 ** attempt * 2, 120)
            log(f"   ⚠️ తాత్కాలిక ఎర్రర్ ({type(e).__name__}). {wait}s తర్వాత రీట్రై {attempt}/{cfg.max_retries}")
            time.sleep(wait)
