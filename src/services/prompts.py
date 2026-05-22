"""
Prompt placeholders kept for compatibility with copied modules.
"""


def get_clean_background_prompt() -> str:
    return "Remove foreground text and objects, keep the original slide background clean and visually consistent."


def get_quality_enhancement_prompt(inpainted_regions=None) -> str:
    return "Polish repaired regions so the slide background looks natural and consistent."


def get_text_attribute_extraction_prompt(content_hint: str = "") -> str:
    return f"Extract text style from the image. {content_hint}".strip()


def get_batch_text_attribute_extraction_prompt(text_elements_json: str) -> str:
    return f"Extract text styles for all elements described here: {text_elements_json}"

