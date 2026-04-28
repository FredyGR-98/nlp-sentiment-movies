"""Smoke test manual para la arquitectura final del proyecto."""

import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def test_imports() -> bool:
    logger.info("Validando imports basicos...")

    try:
        from src.config import INPUT_DIR, OUTPUT_DIR
        from src.domain import build_capacitacion_id
        from src.etl import DataLoader, TextTransformer
        from src.main import PDFScoreProcessor
        from src.nlp import ScoreGenerator, SentimentAnalyzer
        from src.parser import clean_ocr_text, parse_evaluation_table, parse_sections
        from src.scoring import FinalScoreCalculator

        logger.info(f"INPUT_DIR={INPUT_DIR}")
        logger.info(f"OUTPUT_DIR={OUTPUT_DIR}")
        logger.info(f"Processor={PDFScoreProcessor.__name__}")
        logger.info(f"Loader={DataLoader.__name__}")
        logger.info(f"Transformer={TextTransformer.__name__}")
        logger.info(f"Analyzer={SentimentAnalyzer.__name__}")
        logger.info(f"Scorer={ScoreGenerator.__name__}")
        logger.info(f"Parser sections={parse_sections.__name__}")
        logger.info(f"Parser table={parse_evaluation_table.__name__}")
        logger.info(f"OCR cleaner={clean_ocr_text.__name__}")
        logger.info(f"CapID sample={build_capacitacion_id(Path('demo.pdf'), 'Juan Perez', '12/03/2026')}")
        logger.info(f"Score calc={FinalScoreCalculator.__name__}")
        logger.info("Imports OK")
        return True
    except Exception as e:
        logger.error(f"Error en imports: {e}")
        return False


def test_section_and_table_parser() -> bool:
    from src.domain import build_relator_evaluation_rows
    from src.parser import clean_ocr_text, parse_evaluation_table, parse_sections

    logger.info("Probando parser de secciones y tabla...")
    ocr_text = """
    FORMATO EVALUACION DE LA CAPACITACION
    NOMBRE DEL EVENTO: Capacitacion en Atencion al Usuario
    FECHA: 12/03/2026
    NOMBRE DEL DOCENTE: Juan Perez

    ITEM 0 1 2 3 4 5
    CONOCIMIENTO DEL TEMA X
    COMUNICACION X

    OBSERVAC1ONES Y RECOMENDAC10NES
    La capacitacion fue bastante buena, el relator explicaba bien.
    Sin embargo fue muy larga y falt6 mas practica.
    """

    cleaned = clean_ocr_text(ocr_text)
    parsed = parse_sections(cleaned)
    table_rows = parse_evaluation_table(cleaned)
    evaluation_rows = build_relator_evaluation_rows(
        capacitacion_id="cap_demo",
        table_rows=table_rows,
    )

    logger.info(f"Cleaned OCR: {cleaned}")
    logger.info(f"Parser result: {parsed}")
    logger.info(f"Table rows: {table_rows}")
    logger.info(f"Evaluation rows: {evaluation_rows}")

    return (
        parsed["nombre_evento"] == "Capacitación en Atención al Usuario"
        and parsed["fecha"] == "12/03/2026"
        and parsed["relator"] == "Juan Perez"
        and parsed["comentario"] is not None
        and len(table_rows) == 2
        and evaluation_rows[0]["capacitacion_id"] == "cap_demo"
        and evaluation_rows[0]["item"] == "CONOCIMIENTO DEL TEMA"
        and "valor_texto" in evaluation_rows[0]
        and "relator_id" not in evaluation_rows[0]
    )


def test_sentiment_and_final_score() -> bool:
    from src.nlp import ScoreGenerator, SentimentAnalyzer
    from src.scoring import FinalScoreCalculator

    logger.info("Probando sentimiento y score final...")
    analyzer = SentimentAnalyzer()
    scorer = ScoreGenerator()
    final_score = FinalScoreCalculator()
    comment = "La capacitacion fue muy buena, pero falto practica."

    sentiment = analyzer.analyze(comment)
    nlp_score = scorer.generate_score(sentiment)
    evaluation_rows = [
        {"valor_numerico": 4},
        {"valor_numerico": 5},
        {"valor_numerico": 3},
    ]

    score_eval = final_score.compute_score_eval(evaluation_rows)
    score_nlp = final_score.compute_score_nlp(nlp_score["score_0_100"])
    score_final = final_score.compute_score_final(score_eval, score_nlp)
    level = final_score.classify_level(score_final)

    logger.info(f"Sentimiento: {sentiment['sentimiento']}")
    logger.info(f"Score NLP 0-100: {score_nlp}")
    logger.info(f"Score NLP 0-5: {nlp_score['score_escala_5']}")
    logger.info(f"Score eval: {score_eval}")
    logger.info(f"Score final: {score_final}")
    logger.info(f"Nivel: {level}")
    logger.info(f"Insight: {nlp_score['insight']}")
    logger.info(f"Temas: {nlp_score['temas']}")

    return (
        "score_0_100" in nlp_score
        and "score_escala_5" in nlp_score
        and sentiment["tipo"] == "mixto"
        and 0 <= score_eval <= 100
        and 0 <= score_final <= 100
        and 0 <= nlp_score["score_escala_5"] <= 5
        and level in {"BAJO", "MEDIO", "ALTO"}
    )


def test_export() -> bool:
    from src.etl import DataLoader

    logger.info("Probando exportacion multi-hoja...")
    loader = DataLoader()
    output_path = Path("data/output")
    workbook = {
        "CAPACITACIONES": [
            {
                "capacitacion_id": "cap_demo",
                "documento_origen": "demo.pdf",
                "nombre_evento": "Evento Demo",
                "fecha": "12/03/2026",
                "relator": "Juan Perez",
                "score_eval": 80.0,
                "score_nlp": 60.0,
                "score_final": 74.0,
                "nivel": "MEDIO",
            }
        ],
        "RELATOR_EVALUACION": [
            {
                "capacitacion_id": "cap_demo",
                "item": "Conocimiento del tema",
                "valor_numerico": 4,
                "valor_texto": "De acuerdo",
            }
        ],
        "COMENTARIOS": [
            {
                "capacitacion_id": "cap_demo",
                "comentario": "Buen curso.",
                "sentimiento": "positive",
                "score_comentario": 70.0,
                "score_comentario_escala": 3.5,
                "insight": "positivo con buena percepción de claridad",
                "temas": "claridad",
            }
        ],
    }
    file = loader.save_excel_sheets(workbook, output_path, filename="test_output.xlsx")
    logger.info(f"Archivo generado: {file}")
    return file.exists()


def main() -> int:
    checks = [
        ("imports", test_imports),
        ("parser", test_section_and_table_parser),
        ("sentiment", test_sentiment_and_final_score),
        ("export", test_export),
    ]

    results = []
    for name, fn in checks:
        try:
            ok = fn()
            results.append((name, ok))
        except Exception as e:
            logger.error(f"{name}: ERROR - {e}")
            results.append((name, False))

    logger.info("-" * 60)
    for name, ok in results:
        logger.info(f"{name}: {'OK' if ok else 'FAIL'}")

    return 0 if all(ok for _, ok in results) else 1


if __name__ == "__main__":
    sys.exit(main())
