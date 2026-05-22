from pathlib import Path
from typing import Dict

from settings import ENV_LOCAL_FILE


ALLOWED_CONFIG_KEYS = {
    "APP_HOST",
    "APP_PORT",
    "APP_DEBUG",
    "UPLOAD_FOLDER",
    "MINERU_TOKEN",
    "MINERU_API_BASE",
    "BAIDU_OCR_API_KEY",
}


def _read_existing() -> Dict[str, str]:
    if not ENV_LOCAL_FILE.exists():
        return {}
    result: Dict[str, str] = {}
    for line in ENV_LOCAL_FILE.read_text(encoding="utf-8").splitlines():
        if not line or line.strip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        result[key.strip()] = value.strip()
    return result


def save_config(values: Dict[str, str]) -> Path:
    filtered = {key: str(value) for key, value in values.items() if key in ALLOWED_CONFIG_KEYS}
    merged = _read_existing()
    merged.update(filtered)
    ENV_LOCAL_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{key}={value}" for key, value in sorted(merged.items())]
    ENV_LOCAL_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return ENV_LOCAL_FILE
