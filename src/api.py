import logging
import os
import shutil
import uuid
from pathlib import Path
from typing import List

from flask import Flask, jsonify, render_template, request, send_file
from PIL import Image
from werkzeug.utils import secure_filename

from config_store import save_config
from services.export_service import ExportService
from settings import get_settings

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def create_app() -> Flask:
    templates_dir = Path(__file__).resolve().parent / "templates"
    static_dir = Path(__file__).resolve().parent / "static"
    app = Flask(__name__, template_folder=str(templates_dir), static_folder=str(static_dir))
    settings = get_settings()
    storage_dir = settings.storage_dir
    uploads_dir = storage_dir / "uploads"
    exports_dir = storage_dir / "exports"
    work_dir = storage_dir / "work"
    uploads_dir.mkdir(parents=True, exist_ok=True)
    exports_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    app.config["UPLOAD_FOLDER"] = str(storage_dir)
    app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

    @app.get("/api/health")
    def health():
        current = get_settings()
        return jsonify(
            {
                "success": True,
                "data": {
                    "status": "ok",
                    "storage_dir": str(current.storage_dir),
                    "mineru_configured": bool(current.mineru_token),
                    "baidu_ocr_configured": bool(current.baidu_ocr_api_key),
                },
            }
        )

    @app.get("/")
    def index_page():
        return render_template("index.html")

    @app.get("/config")
    def config_page():
        return render_template("config.html")

    @app.get("/api/config")
    def get_config():
        current = get_settings()
        return jsonify({"success": True, "data": current.masked()})

    @app.post("/api/config")
    def update_config():
        payload = request.get_json(silent=True) or {}
        save_config(payload)
        return jsonify({"success": True, "message": "Config saved to .env.local"})

    @app.post("/api/convert")
    def convert_images():
        files = request.files.getlist("files")
        if not files:
            single = request.files.get("file")
            if single:
                files = [single]

        if not files:
            return jsonify({"success": False, "message": "No files uploaded"}), 400

        current = get_settings()
        if not current.mineru_token:
            return jsonify({"success": False, "message": "MINERU_TOKEN is required"}), 400
        if not current.baidu_ocr_api_key:
            return jsonify({"success": False, "message": "BAIDU_OCR_API_KEY is required"}), 400

        job_id = str(uuid.uuid4())[:8]
        job_upload_dir = uploads_dir / job_id
        job_export_dir = exports_dir / job_id
        job_upload_dir.mkdir(parents=True, exist_ok=True)
        job_export_dir.mkdir(parents=True, exist_ok=True)

        image_paths: List[str] = []
        for file in files:
            name = secure_filename(file.filename or "")
            if not name:
                continue
            ext = Path(name).suffix.lower()
            if ext not in IMAGE_EXTENSIONS:
                return jsonify({"success": False, "message": f"Unsupported image type: {ext}"}), 400
            output_path = job_upload_dir / name
            file.save(output_path)
            image_paths.append(str(output_path.resolve()))

        if not image_paths:
            return jsonify({"success": False, "message": "No valid images uploaded"}), 400

        output_name = secure_filename(request.form.get("filename", f"editable_{job_id}.pptx"))
        if not output_name.endswith(".pptx"):
            output_name += ".pptx"
        output_path = job_export_dir / output_name

        extractor_method = request.form.get("extractor_method", "hybrid")
        inpaint_method = request.form.get("inpaint_method", "baidu")
        max_depth = int(request.form.get("max_depth", "1"))
        max_workers = int(request.form.get("max_workers", "4"))

        try:
            with Image.open(image_paths[0]) as first_image:
                slide_width, slide_height = first_image.size

            _, warnings = ExportService.create_editable_pptx_with_recursive_analysis(
                image_paths=image_paths,
                output_file=str(output_path),
                slide_width_pixels=slide_width,
                slide_height_pixels=slide_height,
                max_depth=max_depth,
                max_workers=max_workers,
                text_attribute_extractor=None,
                export_extractor_method=extractor_method,
                export_inpaint_method=inpaint_method,
                fail_fast=True,
            )

            return jsonify(
                {
                    "success": True,
                    "data": {
                        "job_id": job_id,
                        "filename": output_name,
                        "download_url": f"/api/exports/{job_id}/{output_name}",
                        "warnings": warnings.to_summary() if warnings else [],
                    },
                }
            )
        except Exception as exc:
            logger.exception("Conversion failed")
            shutil.rmtree(job_upload_dir, ignore_errors=True)
            shutil.rmtree(job_export_dir, ignore_errors=True)
            return jsonify({"success": False, "message": str(exc)}), 500

    @app.get("/api/exports/<job_id>/<filename>")
    def download_export(job_id: str, filename: str):
        safe_job_id = secure_filename(job_id)
        safe_filename = secure_filename(filename)
        target = exports_dir / safe_job_id / safe_filename
        if not target.exists():
            return jsonify({"success": False, "message": "File not found"}), 404
        return send_file(target, as_attachment=True, download_name=safe_filename)

    return app
