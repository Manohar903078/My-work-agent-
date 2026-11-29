"""సెట్టింగ్స్ అన్నీ ఇక్కడే. .env లేదా environment variables నుండి వస్తాయి."""
import os
from dataclasses import dataclass, field


def _env(name, default):
    return os.getenv(name, default)


@dataclass
class Config:
    api_key: str = field(default_factory=lambda: _env("ANTHROPIC_API_KEY", ""))
    model: str = field(default_factory=lambda: _env("MODEL", "claude-sonnet-5-5"))
    max_tokens: int = field(default_factory=lambda: int(_env("MAX_TOKENS", "4000")))
    max_retries: int = field(default_factory=lambda: int(_env("MAX_RETRIES", "5")))
    output_dir: str = field(default_factory=lambda: _env("OUTPUT_DIR", "results"))
    system_prompt: str = field(default_factory=lambda: _env("SYSTEM_PROMPT", ""))
    dry_run: bool = field(default_factory=lambda: _env("DRY_RUN", "0") == "1")
