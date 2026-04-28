"""Calculos simples para scores de evaluacion y comentarios."""

from __future__ import annotations


class FinalScoreCalculator:
    """Calcula score_eval, score_nlp, score_final y nivel."""

    def compute_score_eval(self, evaluation_rows: list[dict]) -> float:
        values = [
            row["valor_numerico"]
            for row in evaluation_rows
            if row.get("valor_numerico") is not None
        ]
        if not values:
            return 0.0

        average = sum(values) / len(values)
        return round((average / 5) * 100, 2)

    def compute_score_nlp(self, comment_score: float | None) -> float:
        if comment_score is None:
            return 50.0
        return round(comment_score, 2)

    def compute_score_final(self, score_eval: float, score_nlp: float) -> float:
        return round((score_eval * 0.7) + (score_nlp * 0.3), 2)

    def classify_level(self, score_final: float) -> str:
        if score_final <= 49:
            return "BAJO"
        if score_final <= 74:
            return "MEDIO"
        return "ALTO"
