"""
Factories for the standalone editable PPTX project.
"""
import logging
import os
from pathlib import Path
from typing import Optional

from services.ai_providers.image.baidu_inpainting_provider import create_baidu_inpainting_provider
from services.ai_providers.ocr import (
    create_baidu_accurate_ocr_provider,
    create_baidu_table_ocr_provider,
)
from services.file_parser_service import FileParserService

from .extractors import (
    BaiduAccurateOCRElementExtractor,
    BaiduOCRElementExtractor,
    ExtractorRegistry,
    MinerUElementExtractor,
)
from .hybrid_extractor import HybridElementExtractor
from .inpaint_providers import (
    BaiduInpaintProvider,
    DefaultInpaintProvider,
    InpaintProviderRegistry,
)
from .text_attribute_extractors import (
    NullTextAttributeExtractor,
    TextAttributeExtractor,
    TextAttributeExtractorRegistry,
)

logger = logging.getLogger(__name__)


class ExtractorFactory:
    @staticmethod
    def create_hybrid_extractor(parser_service: FileParserService, upload_folder: Path) -> Optional[HybridElementExtractor]:
        mineru_extractor = MinerUElementExtractor(parser_service, upload_folder)
        accurate_provider = create_baidu_accurate_ocr_provider()
        if not accurate_provider:
            return None
        baidu_ocr_extractor = BaiduAccurateOCRElementExtractor(accurate_provider)
        return HybridElementExtractor(
            mineru_extractor=mineru_extractor,
            baidu_ocr_extractor=baidu_ocr_extractor,
        )


class InpaintProviderFactory:
    @staticmethod
    def create_baidu_inpaint_provider() -> Optional[BaiduInpaintProvider]:
        provider = create_baidu_inpainting_provider()
        if not provider:
            return None
        return BaiduInpaintProvider(provider)


class TextAttributeExtractorFactory:
    @staticmethod
    def create_caption_model_extractor() -> TextAttributeExtractor:
        return NullTextAttributeExtractor()

    @staticmethod
    def create_text_attribute_registry() -> TextAttributeExtractorRegistry:
        registry = TextAttributeExtractorRegistry()
        registry.register_default(NullTextAttributeExtractor())
        return registry


class ServiceConfig:
    def __init__(
        self,
        upload_folder: Path,
        extractor_registry: ExtractorRegistry,
        inpaint_registry: InpaintProviderRegistry,
        max_depth: int = 1,
        min_image_size: int = 200,
        min_image_area: int = 40000,
    ):
        self.upload_folder = upload_folder
        self.extractor_registry = extractor_registry
        self.inpaint_registry = inpaint_registry
        self.max_depth = max_depth
        self.min_image_size = min_image_size
        self.min_image_area = min_image_area

    @classmethod
    def from_defaults(
        cls,
        mineru_token: Optional[str] = None,
        mineru_api_base: Optional[str] = None,
        upload_folder: Optional[str] = None,
        extractor_method: Optional[str] = None,
        inpaint_method: Optional[str] = None,
        **kwargs,
    ) -> "ServiceConfig":
        mineru_token = mineru_token or os.getenv("MINERU_TOKEN")
        mineru_api_base = mineru_api_base or os.getenv("MINERU_API_BASE", "https://mineru.net")
        upload_folder = upload_folder or os.getenv("UPLOAD_FOLDER", "./storage")

        if not mineru_token:
            raise ValueError("MINERU_TOKEN is required")

        upload_path = Path(upload_folder).resolve()
        upload_path.mkdir(parents=True, exist_ok=True)

        parser_service = FileParserService(
            mineru_token=mineru_token,
            mineru_api_base=mineru_api_base,
            storage_root=upload_path,
        )

        extractor_registry = ExtractorRegistry()
        method = (extractor_method or "hybrid").lower()
        mineru_extractor = MinerUElementExtractor(parser_service, upload_path)
        hybrid_extractor = ExtractorFactory.create_hybrid_extractor(parser_service, upload_path)

        if method == "hybrid" and hybrid_extractor:
            extractor_registry.register_default(hybrid_extractor)
            logger.info("Using hybrid extractor")
        else:
            extractor_registry.register_default(mineru_extractor)
            logger.info("Using MinerU-only extractor")

        table_provider = create_baidu_table_ocr_provider()
        if table_provider:
            extractor_registry.register_types(
                list(ExtractorRegistry.TABLE_TYPES),
                BaiduOCRElementExtractor(table_provider),
            )

        inpaint_registry = InpaintProviderRegistry()
        inpaint_provider = InpaintProviderFactory.create_baidu_inpaint_provider()
        if inpaint_provider:
            inpaint_registry.register_default(inpaint_provider)
            inpaint_registry.register_types(list(InpaintProviderRegistry.TEXT_TYPES), inpaint_provider)
            inpaint_registry.register_types(list(InpaintProviderRegistry.TABLE_TYPES), inpaint_provider)
            inpaint_registry.register_types(list(InpaintProviderRegistry.IMAGE_TYPES), inpaint_provider)
        else:
            logger.warning("Baidu inpaint provider unavailable; background cleanup will be skipped")

        normalized_inpaint = (inpaint_method or "baidu").lower()
        if normalized_inpaint not in {"baidu", "hybrid"}:
            logger.warning("Unsupported inpaint method '%s', falling back to baidu", normalized_inpaint)

        return cls(
            upload_folder=upload_path,
            extractor_registry=extractor_registry,
            inpaint_registry=inpaint_registry,
            max_depth=kwargs.get("max_depth", 1),
            min_image_size=kwargs.get("min_image_size", 200),
            min_image_area=kwargs.get("min_image_area", 40000),
        )

