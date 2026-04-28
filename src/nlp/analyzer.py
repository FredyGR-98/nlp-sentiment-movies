"""Analizador NLP lexico y basado en reglas para comentarios de capacitacion."""

from __future__ import annotations

import logging
import re
import unicodedata
from collections import defaultdict
from typing import Dict

from src.nlp.lexicon import CONECTORES, NEGATIVOS, POSITIVOS

logger = logging.getLogger(__name__)

RAW_SCORE_MIN = -6.0
RAW_SCORE_MAX = 6.0
POST_CONNECTOR_FACTOR = 1.5


class SentimentAnalyzer:
    """Analizador explicable basado en frases, conectores y pesos."""

    def __init__(self, language: str = "spanish"):
        self.language = language
        self.lexicon = self._build_lexicon()
        self.connectors = [entry["pattern"] for entry in CONECTORES]
        logger.info(f"SentimentAnalyzer inicializado ({language}, lexicon-rules)")

    def analyze(self, text: str) -> Dict:
        if not text or not text.strip():
            logger.warning("Texto vacio para analisis")
            return self._empty_result()

        normalized_text = self._normalize_text(text)
        segments = self._split_segments(normalized_text)

        matches = []
        score_raw = 0.0
        theme_scores = defaultdict(float)
        positive_hits = 0
        negative_hits = 0
        connector_detected = len(segments) > 1

        for segment_index, segment in enumerate(segments):
            factor = POST_CONNECTOR_FACTOR if connector_detected and segment_index > 0 else 1.0
            segment_matches = self._match_segment(segment)

            for match in segment_matches:
                weighted_score = match["peso"] * factor
                match["factor_aplicado"] = factor
                match["score_aplicado"] = weighted_score
                score_raw += weighted_score
                theme_scores[match["tema"]] += weighted_score
                matches.append(match)

                if match["tipo"] == "positivo":
                    positive_hits += 1
                else:
                    negative_hits += 1

        score_raw = max(RAW_SCORE_MIN, min(RAW_SCORE_MAX, score_raw))
        score_nlp = round(((score_raw - RAW_SCORE_MIN) / (RAW_SCORE_MAX - RAW_SCORE_MIN)) * 100, 2)
        score_nlp_escala = round(score_nlp / 20, 1)
        temas = self._extract_themes(theme_scores)
        tipo = self._classify_type(score_nlp, positive_hits, negative_hits, connector_detected)
        insight = self._build_insight(tipo, theme_scores, temas)

        return {
            "sentimiento": tipo,
            "tipo": tipo,
            "score_sentimiento": round(score_raw / RAW_SCORE_MAX, 3),
            "score_nlp": score_nlp,
            "score_nlp_escala": score_nlp_escala,
            "insight": insight,
            "temas": temas,
            "matches": matches,
            "confianza": self._estimate_confidence(matches),
        }

    def analyze_batch(self, texts: list[str]) -> list[Dict]:
        return [self.analyze(text) for text in texts]

    def _build_lexicon(self) -> list[dict]:
        entries = []
        for entry in POSITIVOS:
            entries.append({**entry, "tipo": "positivo"})
        for entry in NEGATIVOS:
            entries.append({**entry, "tipo": "negativo"})

        entries.sort(key=lambda item: (-len(item["pattern"].split()), -len(item["pattern"])))
        return entries

    @staticmethod
    def _normalize_text(text: str) -> str:
        normalized = unicodedata.normalize("NFD", text.lower())
        normalized = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
        normalized = re.sub(r"[^a-z0-9\s]", " ", normalized)
        normalized = re.sub(r"\s+", " ", normalized).strip()
        return normalized

    def _split_segments(self, text: str) -> list[str]:
        if not text:
            return []

        connector_patterns = sorted(self.connectors, key=len, reverse=True)
        regex = r"\b(?:%s)\b" % "|".join(re.escape(pattern) for pattern in connector_patterns)
        parts = [part.strip() for part in re.split(regex, text) if part.strip()]
        return parts or [text]

    def _match_segment(self, segment: str) -> list[dict]:
        matches = []
        used_ranges: list[tuple[int, int]] = []

        for entry in self.lexicon:
            pattern = entry["pattern"]
            regex = r"\b%s\b" % re.escape(pattern)

            for match in re.finditer(regex, segment):
                span = match.span()
                if self._overlaps(span, used_ranges):
                    continue

                used_ranges.append(span)
                matches.append(
                    {
                        "pattern": pattern,
                        "tipo": entry["tipo"],
                        "peso": entry["peso"],
                        "tema": entry["tema"],
                        "segmento": segment,
                    }
                )

        return matches

    @staticmethod
    def _overlaps(span: tuple[int, int], used_ranges: list[tuple[int, int]]) -> bool:
        start, end = span
        for used_start, used_end in used_ranges:
            if start < used_end and end > used_start:
                return True
        return False

    @staticmethod
    def _extract_themes(theme_scores: dict[str, float]) -> list[str]:
        ordered = sorted(
            ((theme, score) for theme, score in theme_scores.items() if score != 0),
            key=lambda item: abs(item[1]),
            reverse=True,
        )
        return [theme for theme, _ in ordered]

    @staticmethod
    def _classify_type(
        score_nlp: float,
        positive_hits: int,
        negative_hits: int,
        connector_detected: bool,
    ) -> str:
        if positive_hits and negative_hits:
            return "mixto"
        if connector_detected and (positive_hits or negative_hits):
            if 40 <= score_nlp <= 60:
                return "mixto"
        if score_nlp > 60:
            return "positivo"
        if score_nlp < 40:
            return "negativo"
        return "mixto"

    def _build_insight(self, tipo: str, theme_scores: dict[str, float], temas: list[str]) -> str:
        if not temas:
            if tipo == "positivo":
                return "positivo sin observaciones especificas destacadas"
            if tipo == "negativo":
                return "negativo sin categoria especifica dominante"
            return "mixto o neutro sin señales claras"

        negative_themes = [theme for theme in temas if theme_scores.get(theme, 0) < 0]
        positive_themes = [theme for theme in temas if theme_scores.get(theme, 0) > 0]

        if tipo == "positivo":
            focus = " y ".join(positive_themes[:2] or temas[:2])
            return f"positivo con buena percepción de {focus}"
        if tipo == "negativo":
            focus = " y ".join(negative_themes[:2] or temas[:2])
            return f"negativo por problemas de {focus}"

        if negative_themes:
            focus = " y ".join(negative_themes[:2])
            return f"mixto con críticas sobre {focus}"

        focus = " y ".join(temas[:2])
        return f"mixto con observaciones sobre {focus}"

    @staticmethod
    def _estimate_confidence(matches: list[dict]) -> float:
        if not matches:
            return 0.0
        confidence = min(1.0, 0.2 + (0.15 * len(matches)))
        return round(confidence, 2)

    @staticmethod
    def _empty_result() -> Dict:
        return {
            "sentimiento": "mixto",
            "tipo": "mixto",
            "score_sentimiento": 0.0,
            "score_nlp": 50.0,
            "score_nlp_escala": 2.5,
            "insight": "sin señales claras en el comentario",
            "temas": [],
            "matches": [],
            "confianza": 0.0,
        }
