"""Helpers de dominio para construir registros del sistema."""

from src.domain.builders import (
    EVALUATION_TEXT_MAP,
    build_capacitacion_id,
    build_capacitaciones_row,
    build_comments_row,
    build_relator_evaluation_rows,
)

__all__ = [
    "EVALUATION_TEXT_MAP",
    "build_capacitacion_id",
    "build_capacitaciones_row",
    "build_comments_row",
    "build_relator_evaluation_rows",
]
