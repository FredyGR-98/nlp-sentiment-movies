"""Prueba manual para procesar un PDF o imagen con la logica final del sistema."""

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

from src.etl.loader import DataLoader
from src.main import PDFScoreProcessor

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Prueba OCR + parser + scoring con un PDF o una imagen.",
    )
    parser.add_argument("file_path", help="Ruta al PDF o imagen a procesar.")
    parser.add_argument(
        "--lang",
        default=None,
        help="Idioma OCR a usar, por ejemplo 'spa' o 'eng'.",
    )
    parser.add_argument(
        "--hide-ocr",
        action="store_true",
        help="Oculta el texto OCR completo y muestra solo los datos estructurados.",
    )
    parser.add_argument(
        "--hide-cleaned",
        action="store_true",
        help="Oculta el texto OCR post-procesado.",
    )
    parser.add_argument(
        "--no-nlp",
        action="store_true",
        help="Desactiva NLP y deja score_nlp neutral.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    file_path = Path(args.file_path)
    if not file_path.exists():
        logger.error(f"No existe el archivo: {file_path}")
        return 1

    processor = PDFScoreProcessor(apply_nlp=not args.no_nlp)
    if args.lang:
        processor.ocr.language = args.lang

    try:
        document_result = processor.process_document(file_path)
    except Exception as e:
        logger.error(f"Error procesando documento: {e}")
        return 1

    workbook_data = {
        "CAPACITACIONES": [document_result["capacitacion"]],
        "RELATOR_EVALUACION": document_result["relator_evaluacion"] or [processor._empty_evaluation_row()],
        "COMENTARIOS": [document_result["comentario"]],
    }

    loader = DataLoader()
    output_path = Path("data/output")
    try:
        excel_path = loader.save_excel_sheets(
            workbook_data,
            output_path,
            filename=f"{file_path.stem}_parsed.xlsx",
        )
    except PermissionError:
        fallback_name = f"{file_path.stem}_parsed_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        logger.warning("El archivo Excel estaba abierto. Se generara una copia con timestamp.")
        excel_path = loader.save_excel_sheets(
            workbook_data,
            output_path,
            filename=fallback_name,
        )

    print("\n" + "=" * 70)
    print("DOCUMENTO PROCESADO")
    print("=" * 70)
    print(f"Archivo: {file_path}")
    print(f"Idioma OCR: {processor.ocr.language}")
    print(f"Capacitacion ID: {document_result['capacitacion_id']}")
    print(f"Relator: {document_result['relator']}")

    if not args.hide_ocr:
        print("\n" + "-" * 70)
        print("TEXTO OCR")
        print("-" * 70)
        print(document_result["raw_text"] or "[Sin texto OCR]")

    if not args.hide_cleaned:
        print("\n" + "-" * 70)
        print("TEXTO OCR LIMPIO")
        print("-" * 70)
        print(document_result["cleaned_text"] or "[Sin texto limpio]")

    print("\n" + "-" * 70)
    print("CAPACITACION")
    print("-" * 70)
    print(json.dumps(document_result["capacitacion"], ensure_ascii=False, indent=2))

    print("\n" + "-" * 70)
    print("RELATOR_EVALUACION")
    print("-" * 70)
    print(json.dumps(document_result["relator_evaluacion"], ensure_ascii=False, indent=2))

    print("\n" + "-" * 70)
    print("COMENTARIO")
    print("-" * 70)
    print(json.dumps(document_result["comentario"], ensure_ascii=False, indent=2))

    print("\nExcel generado:", excel_path)
    print("=" * 70)

    return 0


if __name__ == "__main__":
    sys.exit(main())
