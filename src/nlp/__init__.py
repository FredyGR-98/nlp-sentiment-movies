"""Modulo NLP del proyecto."""

from src.nlp.analyzer import SentimentAnalyzer
from src.nlp.scorer import ScoreGenerator

__all__ = [
    "SentimentAnalyzer",
    "ScoreGenerator",
]
