import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"
ENV_LOCAL_FILE = PROJECT_ROOT / ".env.local"


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class AppSettings:
    host: str
    port: int
    debug: bool
    storage_dir: Path
    mineru_token: str
    mineru_api_base: str
    baidu_ocr_api_key: str

    def masked(self) -> Dict[str, str]:
        return {
            "APP_HOST": self.host,
            "APP_PORT": str(self.port),
            "APP_DEBUG": str(self.debug).lower(),
            "UPLOAD_FOLDER": str(self.storage_dir),
            "MINERU_API_BASE": self.mineru_api_base,
            "MINERU_TOKEN": mask_secret(self.mineru_token),
            "BAIDU_OCR_API_KEY": mask_secret(self.baidu_ocr_api_key),
        }


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"


def get_settings() -> AppSettings:
    load_dotenv(ENV_FILE, override=False)
    load_dotenv(ENV_LOCAL_FILE, override=True)
    return AppSettings(
        host=os.getenv("APP_HOST", "127.0.0.1"),
        port=int(os.getenv("APP_PORT", "5010")),
        debug=_bool_env("APP_DEBUG", False),
        storage_dir=Path(os.getenv("UPLOAD_FOLDER", str(PROJECT_ROOT / "storage"))).resolve(),
        mineru_token=os.getenv("MINERU_TOKEN", ""),
        mineru_api_base=os.getenv("MINERU_API_BASE", "https://mineru.net"),
        baidu_ocr_api_key=os.getenv("BAIDU_OCR_API_KEY", ""),
    )
