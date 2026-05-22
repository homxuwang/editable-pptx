"""
Minimal MinerU parser service for the standalone editable PPTX project.
"""
import io
import logging
import os
import tempfile
import time
import uuid
import zipfile
from pathlib import Path
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class FileParserService:
    """Upload a PDF to MinerU, poll the result, and extract files locally."""

    def __init__(self, mineru_token: str, mineru_api_base: str = "https://mineru.net", storage_root: Optional[Path] = None):
        self.mineru_token = mineru_token
        self.mineru_api_base = mineru_api_base.rstrip("/")
        self.storage_root = Path(storage_root or "./storage").resolve()
        self.mineru_files_root = self.storage_root / "work" / "mineru_files"
        self.mineru_files_root.mkdir(parents=True, exist_ok=True)

        self.get_upload_url_api = f"{self.mineru_api_base}/api/v4/file-urls/batch"
        self.get_result_api_template = f"{self.mineru_api_base}/api/v4/extract-results/batch/{{}}"

    def parse_file(self, file_path: str, filename: str) -> tuple[Optional[str], Optional[str], Optional[str], Optional[str], int]:
        """
        Return:
            (batch_id, markdown_content, extract_id, error_message, failed_image_count)
        """
        try:
            batch_id, upload_url, error = self._get_upload_url(filename)
            if error:
                return None, None, None, error, 0

            error = self._upload_file(file_path, upload_url)
            if error:
                return batch_id, None, None, error, 0

            markdown_content, extract_id, error = self._poll_result(batch_id)
            return batch_id, markdown_content, extract_id, error, 0
        except Exception as exc:
            logger.exception("MinerU parsing failed")
            return None, None, None, str(exc), 0

    def _get_upload_url(self, filename: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.mineru_token}",
        }
        payload = {
            "files": [{"name": filename}],
            "model_version": "vlm",
        }
        try:
            response = requests.post(self.get_upload_url_api, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            if result.get("code") != 0:
                return None, None, result.get("msg", "failed to get MinerU upload url")
            return result["data"]["batch_id"], result["data"]["file_urls"][0], None
        except requests.RequestException as exc:
            return None, None, str(exc)

    def _upload_file(self, file_path: str, upload_url: str) -> Optional[str]:
        try:
            with open(file_path, "rb") as handle:
                response = requests.put(upload_url, data=handle, timeout=300)
                response.raise_for_status()
            return None
        except (OSError, requests.RequestException) as exc:
            return str(exc)

    def _poll_result(self, batch_id: str, max_wait_time: int = 600) -> tuple[Optional[str], Optional[str], Optional[str]]:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.mineru_token}",
        }
        result_url = self.get_result_api_template.format(batch_id)
        started_at = time.time()

        while True:
            if time.time() - started_at > max_wait_time:
                return None, None, f"MinerU timeout after {max_wait_time} seconds"

            try:
                response = requests.get(result_url, headers=headers, timeout=30)
                response.raise_for_status()
                payload = response.json()
                if payload.get("code") != 0:
                    return None, None, payload.get("msg", "failed to query MinerU status")

                extract_result = payload["data"]["extract_result"][0]
                state = extract_result.get("state")
                if state == "done":
                    return self._download_markdown(extract_result["full_zip_url"])
                if state == "failed":
                    return None, None, extract_result.get("err_msg", "MinerU parsing failed")
                time.sleep(2)
            except requests.RequestException as exc:
                logger.warning("MinerU polling error: %s", exc)
                time.sleep(2)

    def _download_markdown(self, zip_url: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
        try:
            response = requests.get(zip_url, timeout=60)
            response.raise_for_status()

            extract_id = str(uuid.uuid4())[:8]
            output_dir = self.mineru_files_root / extract_id
            output_dir.mkdir(parents=True, exist_ok=True)

            markdown_content = None
            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                archive.extractall(output_dir)
                for name in archive.namelist():
                    if name.lower().endswith(".md"):
                        md_path = output_dir / name
                        markdown_content = md_path.read_text(encoding="utf-8")
                        break

            return markdown_content, extract_id, None
        except Exception as exc:
            logger.exception("Failed to download MinerU result ZIP")
            return None, None, str(exc)

