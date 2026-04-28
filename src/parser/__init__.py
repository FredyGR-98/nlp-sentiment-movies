"""Parser de secciones para texto OCR de formularios."""

from src.parser.ocr_cleaner import clean_ocr_text
from src.parser.section_parser import parse_sections
from src.parser.table_parser import build_table_matrix_rows, build_table_visual_rows, parse_evaluation_table

__all__ = [
    "clean_ocr_text",
    "parse_sections",
    "parse_evaluation_table",
    "build_table_matrix_rows",
    "build_table_visual_rows",
]
