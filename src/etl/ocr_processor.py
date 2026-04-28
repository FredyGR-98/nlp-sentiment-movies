"""
OCR - Procesamiento de imagenes con Tesseract.
"""

import logging
from typing import List, Optional

from PIL import Image
import pytesseract

from src.config import OCR_LANGUAGE, TESSERACT_PATH

logger = logging.getLogger(__name__)


class OCRProcessor:
    """Extrae texto y posiciones desde imagenes usando Tesseract OCR."""

    def __init__(self, language: str = OCR_LANGUAGE, tesseract_path: Optional[str] = None):
        if tesseract_path or TESSERACT_PATH:
            pytesseract.pytesseract.tesseract_cmd = tesseract_path or TESSERACT_PATH

        self.language = language
        self.cache = {}

        logger.info(f"OCRProcessor inicializado. Idioma: {language}")

    def process_pages(self, images: List[Image.Image]) -> List[str]:
        texts = []

        for idx, image in enumerate(images, 1):
            text = self.process_single_image(image)
            texts.append(text)
            logger.debug(f"OCR pagina {idx}: {len(text)} caracteres")

        return texts

    def process_single_image(self, image: Image.Image) -> str:
        try:
            image = self._preprocess_image(image)
            text = pytesseract.image_to_string(
                image,
                lang=self.language,
                config="--psm 3",
            )
            return text.strip()
        except Exception as e:
            logger.error(f"Error en OCR: {e}")
            return ""

    def extract_word_boxes(self, image: Image.Image, psm: int = 3) -> list[dict]:
        """Obtiene palabras OCR con posicion para parsing estructurado."""
        try:
            image = self._preprocess_image(image)
            data = pytesseract.image_to_data(
                image,
                lang=self.language,
                output_type=pytesseract.Output.DICT,
                config=f"--psm {psm}",
            )

            boxes = []
            for index, text in enumerate(data["text"]):
                text = text.strip()
                if not text:
                    continue

                boxes.append(
                    {
                        "text": text,
                        "left": int(data["left"][index]),
                        "top": int(data["top"][index]),
                        "width": int(data["width"][index]),
                        "height": int(data["height"][index]),
                        "conf": self._safe_confidence(data["conf"][index]),
                    }
                )

            return boxes
        except Exception as e:
            logger.debug(f"Error obteniendo word boxes: {e}")
            return []

    def extract_character_boxes(self, image: Image.Image, psm: int = 6) -> list[dict]:
        """Obtiene caracteres OCR con posicion, util para inferir columnas."""
        try:
            image = self._preprocess_image(image)
            height = image.height
            raw_boxes = pytesseract.image_to_boxes(
                image,
                lang=self.language,
                config=f"--psm {psm}",
            )

            boxes = []
            for line in raw_boxes.splitlines():
                parts = line.split()
                if len(parts) < 5:
                    continue

                char = parts[0]
                x1, y1, x2, y2 = map(int, parts[1:5])
                top = height - y2
                bottom = height - y1
                boxes.append(
                    {
                        "char": char,
                        "left": x1,
                        "top": top,
                        "right": x2,
                        "bottom": bottom,
                        "center_x": (x1 + x2) / 2,
                        "center_y": (top + bottom) / 2,
                    }
                )

            return boxes
        except Exception as e:
            logger.debug(f"Error obteniendo character boxes: {e}")
            return []

    def _preprocess_image(self, image: Image.Image) -> Image.Image:
        if image.mode != "L":
            image = image.convert("L")
        return image

    def get_confidence_scores(self, image: Image.Image) -> dict:
        try:
            data = pytesseract.image_to_data(
                image,
                lang=self.language,
                output_type=pytesseract.Output.DICT,
            )

            confidences = [self._safe_confidence(value) for value in data["conf"]]
            confidences = [value for value in confidences if value > 0]
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0

            return {
                "average_confidence": avg_confidence / 100,
                "num_words": len(confidences),
            }
        except Exception as e:
            logger.debug(f"Error obteniendo confianza: {e}")
            return {"average_confidence": 0, "num_words": 0}

    @staticmethod
    def _safe_confidence(value) -> int:
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    processor = OCRProcessor()
    print("OCRProcessor listo")
    print(f"Idioma: {processor.language}")
