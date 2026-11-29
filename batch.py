"""ప్రాంప్ట్స్ ఫైల్ చదవడం. ప్రాంప్ట్స్ మధ్య `---` లైన్ ఉండాలి."""
import hashlib


def load_prompts(path: str) -> list[str]:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    parts, current = [], []
    for line in text.splitlines():
        if line.strip() == "---":
            parts.append("\n".join(current).strip())
            current = []
        else:
            current.append(line)
    parts.append("\n".join(current).strip())
    return [p for p in parts if p]


def prompt_hash(prompt: str) -> str:
    return hashlib.sha1(prompt.encode("utf-8")).hexdigest()[:12]
