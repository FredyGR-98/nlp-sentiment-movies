"""
EXTRACT - Extraccion de PDFs
Responsable de leer archivos PDF y extraer paginas como imagenes.
"""

import logging
from pathlib import Path
from typing import List, Optional

from PIL import Image

try:
    from pdf2image import convert_from_path
except ImportError:
    convert_from_path = None

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

from src.config import POPPLER_PATH

logger = logging.getLogger(__name__)


class PDFExtractor:
    """Extrae paginas de archivos PDF como imagenes para OCR."""

    def __init__(self, dpi: int = 150):
        if convert_from_path is None:
            raise ImportError("Instala pdf2image: pip install pdf2image")

        self.dpi = dpi
        logger.debug(f"PDFExtractor inicializado con DPI={dpi}")

    def extract_pages(
        self,
        pdf_path: Path,
        max_pages: Optional[int] = None,
    ) -> List[Image.Image]:
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF no encontrado: {pdf_path}")

        try:
            logger.info(f"Extrayendo paginas de: {pdf_path.name}")
            convert_kwargs = {
                "dpi": self.dpi,
                "fmt": "ppm",
            }
            if POPPLER_PATH:
                convert_kwargs["poppler_path"] = POPPLER_PATH

            images = convert_from_path(str(pdf_path), **convert_kwargs)

            if max_pages:
                images = images[:max_pages]

            logger.info(f"Extraidas {len(images)} pagina(s)")
            return images
        except Exception as e:
            logger.error(f"Error extrayendo PDF {pdf_path.name}: {e}")
            raise

    def extract_metadata(self, pdf_path: Path) -> dict:
        if PdfReader is None:
            logger.warning("pypdf no instalado, saltando metadata")
            return {}

        try:
            with open(pdf_path, "rb") as f:
                reader = PdfReader(f)
                metadata = reader.metadata or {}
                return {
                    "title": metadata.get("/Title", ""),
                    "author": metadata.get("/Author", ""),
                    "subject": metadata.get("/Subject", ""),
                    "created": metadata.get("/CreationDate", ""),
                    "pages": len(reader.pages),
                }
        except Exception as e:
            logger.warning(f"Error extrayendo metadatos: {e}")
            return {}
