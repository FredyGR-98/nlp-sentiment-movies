"""Constructores simples para IDs y filas del Excel final."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

EVALUATION_TEXT_MAP = {
    0: "Muy en desacuerdo",
    1: "En desacuerdo",
    2: "Parcialmente en desacuerdo",
    3: "Neutral",
    4: "De acuerdo",
    5: "Muy de acuerdo",
}


def slugify(value: str | None, fallback: str = "sin_valor") -> str:
    """Convierte texto a un slug simple y estable."""
    if not value:
        return fallback

    normalized = unicodedata.normalize("NFD", value)
    normalized = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
    normalized = normalized.lower()
    normalized = re.sub(r"[^a-z0-9]+", "_", normalized)
    normalized = normalized.strip("_")
    return normalized or fallback


def normalize_date_token(date_value: str | None) -> str | None:
    """Transforma fechas como 12/03/2026 a 20260312 para IDs."""
    if not date_value:
        return None

    match = re.match(r"^\s*(\d{1,2})[\/\-](\d{1,2})[\/\-](\d{2,4})\s*$", date_value)
    if not match:
        return None

    day, month, year = match.groups()
    year = year if len(year) == 4 else f"20{year}"
    return f"{year}{int(month):02d}{int(day):02d}"


def build_capacitacion_id(file_path: Path, relator: str | None, fecha: str | None) -> str:
    """Genera un ID natural basado en fecha + relator + archivo."""
    date_token = normalize_date_token(fecha)
    file_token = slugify(file_path.stem, fallback="documento")
    relator_token = slugify(relator, fallback=file_token)
    if date_token:
        return f"{date_token}_{relator_token}_{file_token}"
    return file_token


def build_relator_evaluation_rows(
    capacitacion_id: str,
    table_rows: list[dict],
) -> list[dict]:
    """Construye filas normalizadas por item evaluado."""
    rows = []

    for row in table_rows:
        valor_numerico = row.get("puntaje")
        rows.append(
            {
                "capacitacion_id": capacitacion_id,
                "item": row.get("item"),
                "valor_numerico": valor_numerico,
                "valor_texto": EVALUATION_TEXT_MAP.get(valor_numerico) if valor_numerico is not None else None,
            }
        )

    return rows


def build_comments_row(
    capacitacion_id: str,
    comentario: str | None,
    sentimiento: str,
    score_comentario: float,
    score_comentario_escala: float,
    insight: str,
    temas: list[str],
) -> dict:
    """Construye la fila de comentarios."""
    return {
        "capacitacion_id": capacitacion_id,
        "comentario": comentario or "",
        "sentimiento": sentimiento,
        "score_comentario": score_comentario,
        "score_comentario_escala": score_comentario_escala,
        "insight": insight,
        "temas": ", ".join(temas),
    }


def build_capacitaciones_row(
    capacitacion_id: str,
    documento_origen: str,
    nombre_evento: str | None,
    fecha: str | None,
    relator: str | None,
    score_eval: float,
    score_nlp: float,
    score_nlp_escala: float,
    score_final: float,
    nivel: str,
) -> dict:
    """Construye la fila maestra de capacitaciones."""
    return {
        "capacitacion_id": capacitacion_id,
        "documento_origen": documento_origen,
        "nombre_evento": nombre_evento,
        "fecha": fecha,
        "relator": relator,
        "score_eval": score_eval,
        "score_nlp": score_nlp,
        "score_nlp_escala": score_nlp_escala,
        "score_final": score_final,
        "nivel": nivel,
    }
