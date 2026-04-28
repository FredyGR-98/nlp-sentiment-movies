"""Funciones simples para exponer los resultados del NLP lexico."""

import logging
from typing import Dict

logger = logging.getLogger(__name__)


class ScoreGenerator:
    """Estandariza la salida del analizador NLP para el pipeline."""

    def __init__(self):
        logger.info("ScoreGenerator inicializado (lexicon-rules)")

    def generate_score(self, sentiment_data: Dict) -> Dict:
        score_nlp = round(float(sentiment_data.get("score_nlp", 50.0)), 2)
        score_nlp_escala = round(float(sentiment_data.get("score_nlp_escala", score_nlp / 20)), 1)

        return {
            "score_0_100": score_nlp,
            "score_escala_5": score_nlp_escala,
            "tipo": sentiment_data.get("tipo", "mixto"),
            "insight": sentiment_data.get("insight", ""),
            "temas": sentiment_data.get("temas", []),
            "matches": sentiment_data.get("matches", []),
            "score_confianza": sentiment_data.get("confianza", 0.0),
        }
