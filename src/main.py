"""Pipeline principal: carpeta input -> OCR -> parser -> scores -> Excel."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from PIL import Image

from src.config import INPUT_DIR, OUTPUT_DIR
from src.domain import (
    build_capacitacion_id,
    build_capacitaciones_row,
    build_comments_row,
    build_relator_evaluation_rows,
)
from src.etl.extractor import PDFExtractor
from src.etl.loader import DataLoader
from src.etl.ocr_processor import OCRProcessor
from src.etl.transformer import TextTransformer
from src.nlp.analyzer import SentimentAnalyzer
from src.nlp.scorer import ScoreGenerator
from src.parser import clean_ocr_text, parse_evaluation_table, parse_sections
from src.scoring import FinalScoreCalculator

logger = logging.getLogger(__name__)

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


class PDFScoreProcessor:
    """Orquestador simple del flujo completo del sistema."""

    def __init__(self, apply_nlp: bool = True):
        self.extractor = PDFExtractor()
        self.ocr = OCRProcessor()
        self.transformer = TextTransformer()
        self.loader = DataLoader()
        self.analyzer = SentimentAnalyzer() if apply_nlp else None
        self.scorer = ScoreGenerator() if apply_nlp else None
        self.final_score = FinalScoreCalculator()
        self.apply_nlp = apply_nlp

        logger.info(f"Procesador inicializado. NLP: {apply_nlp}")

    def process_pdf_folder(
        self,
        input_path: Optional[Path] = None,
        output_path: Optional[Path] = None,
        output_format: str = "xlsx",
    ) -> dict:
        input_path = Path(input_path or INPUT_DIR)
        output_path = Path(output_path or OUTPUT_DIR)

        logger.info(f"Iniciando procesamiento de documentos en: {input_path}")

        document_files = self._collect_input_files(input_path)
        if not document_files:
            logger.warning(f"No se encontraron documentos en {input_path}")
            return {"status": "no_files", "count": 0}

        capacitaciones_rows = []
        evaluacion_rows = []
        comentarios_rows = []

        for idx, file_path in enumerate(document_files, 1):
            logger.info(f"Procesando [{idx}/{len(document_files)}]: {file_path.name}")
            try:
                document_result = self.process_document(file_path)
            except Exception as e:
                logger.error(f"Error procesando {file_path.name}: {e}")
                continue

            capacitaciones_rows.append(document_result["capacitacion"])
            evaluacion_rows.extend(document_result["relator_evaluacion"])
            comentarios_rows.append(document_result["comentario"])

        if not capacitaciones_rows:
            logger.warning("No se generaron resultados")
            return {"status": "no_results", "count": 0}

        workbook_data = {
            "CAPACITACIONES": capacitaciones_rows,
            "RELATOR_EVALUACION": evaluacion_rows or [self._empty_evaluation_row()],
            "COMENTARIOS": comentarios_rows,
        }

        if output_format == "xlsx":
            output_file = self.loader.save_excel_sheets(workbook_data, output_path)
        else:
            output_file = self.loader.save_results(
                capacitaciones_rows,
                output_path,
                format=output_format,
            )

        logger.info(f"Resultados guardados en: {output_file}")
        return {
            "status": "success",
            "count": len(capacitaciones_rows),
            "output_file": str(output_file),
        }

    def process_document(self, file_path: Path) -> dict:
        metadata = self.extractor.extract_metadata(file_path) if file_path.suffix.lower() == ".pdf" else {}
        raw_text, word_boxes, char_boxes = self._extract_document_content(file_path)
        cleaned_ocr = clean_ocr_text(raw_text)
        parsed = parse_sections(cleaned_ocr)
        table_rows = parse_evaluation_table(cleaned_ocr, word_boxes=word_boxes, char_boxes=char_boxes)

        documento_origen = file_path.name
        fecha = parsed.get("fecha") or metadata.get("created") or None
        relator = parsed.get("relator")
        capacitacion_id = build_capacitacion_id(file_path, relator, fecha)

        relator_evaluacion_rows = build_relator_evaluation_rows(
            capacitacion_id=capacitacion_id,
            table_rows=table_rows,
        )

        score_eval = self.final_score.compute_score_eval(relator_evaluacion_rows)

        comentario = parsed.get("comentario")
        nlp_result = self._analyze_comment(comentario)
        score_nlp = self.final_score.compute_score_nlp(nlp_result["score_nlp"])
        score_final = self.final_score.compute_score_final(score_eval, score_nlp)
        nivel = self.final_score.classify_level(score_final)

        capacitacion_row = build_capacitaciones_row(
            capacitacion_id=capacitacion_id,
            documento_origen=documento_origen,
            nombre_evento=parsed.get("nombre_evento"),
            fecha=fecha,
            relator=relator,
            score_eval=score_eval,
            score_nlp=score_nlp,
            score_nlp_escala=nlp_result["score_nlp_escala"],
            score_final=score_final,
            nivel=nivel,
        )
        comentario_row = build_comments_row(
            capacitacion_id=capacitacion_id,
            comentario=comentario,
            sentimiento=nlp_result["tipo"],
            score_comentario=score_nlp,
            score_comentario_escala=nlp_result["score_nlp_escala"],
            insight=nlp_result["insight"],
            temas=nlp_result["temas"],
        )

        return {
            "documento_origen": documento_origen,
            "capacitacion_id": capacitacion_id,
            "relator": relator,
            "raw_text": raw_text,
            "cleaned_text": cleaned_ocr,
            "parsed": parsed,
            "table_rows": table_rows,
            "capacitacion": capacitacion_row,
            "relator_evaluacion": relator_evaluacion_rows,
            "comentario": comentario_row,
        }

    def _collect_input_files(self, input_path: Path) -> list[Path]:
        files = []
        for path in sorted(input_path.iterdir()):
            if not path.is_file():
                continue
            if path.suffix.lower() == ".pdf" or path.suffix.lower() in IMAGE_SUFFIXES:
                files.append(path)
        return files

    def _extract_document_content(self, file_path: Path) -> tuple[str, list[dict], list[dict]]:
        suffix = file_path.suffix.lower()

        if suffix == ".pdf":
            pages = self.extractor.extract_pages(file_path)
            texts = self.ocr.process_pages(pages)
            first_page = pages[0] if pages else None
            word_boxes = self.ocr.extract_word_boxes(first_page) if first_page is not None else []
            char_boxes = self.ocr.extract_character_boxes(first_page) if first_page is not None else []
            raw_text = "\n\n".join(text for text in texts if text)
            return raw_text, word_boxes, char_boxes

        if suffix in IMAGE_SUFFIXES:
            with Image.open(file_path) as image:
                loaded = image.copy()
            raw_text = self.ocr.process_single_image(loaded)
            word_boxes = self.ocr.extract_word_boxes(loaded)
            char_boxes = self.ocr.extract_character_boxes(loaded)
            return raw_text, word_boxes, char_boxes

        raise ValueError(f"Formato no soportado: {suffix}")

    def _analyze_comment(self, comentario: str | None) -> dict:
        if not self.apply_nlp or self.analyzer is None or self.scorer is None:
            return {
                "tipo": "mixto",
                "score_nlp": 50.0,
                "score_nlp_escala": 2.5,
                "insight": "sin señales claras en el comentario",
                "temas": [],
                "matches": [],
            }

        comentario_limpio = self.transformer.clean_text(comentario or "")
        sentiment_data = self.analyzer.analyze(comentario_limpio)
        score_data = self.scorer.generate_score(sentiment_data)
        return {
            "tipo": score_data["tipo"],
            "score_nlp": score_data["score_0_100"],
            "score_nlp_escala": score_data["score_escala_5"],
            "insight": score_data["insight"],
            "temas": score_data["temas"],
            "matches": score_data["matches"],
        }

    @staticmethod
    def _empty_evaluation_row() -> dict:
        return {
            "capacitacion_id": None,
            "item": None,
            "valor_numerico": None,
            "valor_texto": None,
        }


def process_pdf_folder(
    input_path: Optional[Path] = None,
    output_path: Optional[Path] = None,
    apply_nlp: bool = True,
    output_format: str = "xlsx",
) -> dict:
    processor = PDFScoreProcessor(apply_nlp=apply_nlp)
    return processor.process_pdf_folder(input_path, output_path, output_format)


if __name__ == "__main__":
    import logging.config
    from src.config import LOGGING_CONFIG

    logging.config.dictConfig(LOGGING_CONFIG)

    result = process_pdf_folder(apply_nlp=True)
    print("\n" + "=" * 60)
    print("RESULTADO DEL PROCESAMIENTO")
    print("=" * 60)
    for key, value in result.items():
        print(f"{key}: {value}")
