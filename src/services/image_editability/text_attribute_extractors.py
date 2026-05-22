"""
Minimal text style extraction layer.

The standalone project keeps the interface but defaults to a no-op extractor.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

from PIL import Image


@dataclass
class ColoredSegment:
    text: str
    color_rgb: Tuple[int, int, int] = (0, 0, 0)
    is_latex: bool = False


@dataclass
class TextStyleResult:
    font_color_rgb: Tuple[int, int, int] = (0, 0, 0)
    colored_segments: List[ColoredSegment] = field(default_factory=list)
    is_bold: bool = False
    is_italic: bool = False
    is_underline: bool = False
    text_alignment: Optional[str] = None
    confidence: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "font_color_rgb": list(self.font_color_rgb),
            "colored_segments": [
                {
                    "text": segment.text,
                    "color_rgb": list(segment.color_rgb),
                    "is_latex": segment.is_latex,
                }
                for segment in self.colored_segments
            ],
            "is_bold": self.is_bold,
            "is_italic": self.is_italic,
            "is_underline": self.is_underline,
            "text_alignment": self.text_alignment,
            "confidence": self.confidence,
            "metadata": self.metadata,
        }


class TextAttributeExtractor(ABC):
    @abstractmethod
    def extract(self, image: Union[str, Image.Image], text_content: Optional[str] = None, **kwargs) -> TextStyleResult:
        raise NotImplementedError

    def supports_batch(self) -> bool:
        return False

    def extract_batch(self, items: List[Tuple[Union[str, Image.Image], Optional[str]]], **kwargs) -> List[TextStyleResult]:
        return [self.extract(image=item[0], text_content=item[1], **kwargs) for item in items]


class NullTextAttributeExtractor(TextAttributeExtractor):
    def extract(self, image: Union[str, Image.Image], text_content: Optional[str] = None, **kwargs) -> TextStyleResult:
        return TextStyleResult(confidence=0.0, metadata={"source": "null_extractor"})

    def extract_batch_with_full_image(self, full_image: Union[str, Image.Image], text_elements: List[Dict[str, Any]], **kwargs) -> Dict[str, TextStyleResult]:
        return {
            element["element_id"]: TextStyleResult(confidence=0.0, metadata={"source": "null_extractor"})
            for element in text_elements
        }


CaptionModelTextAttributeExtractor = NullTextAttributeExtractor


class TextAttributeExtractorRegistry:
    def __init__(self):
        self._type_mapping: Dict[str, TextAttributeExtractor] = {}
        self._default_extractor: Optional[TextAttributeExtractor] = None

    def register(self, element_type: str, extractor: TextAttributeExtractor) -> "TextAttributeExtractorRegistry":
        self._type_mapping[element_type] = extractor
        return self

    def register_types(self, element_types: List[str], extractor: TextAttributeExtractor) -> "TextAttributeExtractorRegistry":
        for element_type in element_types:
            self.register(element_type, extractor)
        return self

    def register_default(self, extractor: TextAttributeExtractor) -> "TextAttributeExtractorRegistry":
        self._default_extractor = extractor
        return self

    def get_extractor(self, element_type: Optional[str]) -> Optional[TextAttributeExtractor]:
        if element_type is None:
            return self._default_extractor
        return self._type_mapping.get(element_type, self._default_extractor)

