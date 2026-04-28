"""
LOAD - Exportacion de resultados
Responsable de guardar registros estructurados a CSV, Excel o JSON.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class DataLoader:
    """Carga y exporta datos procesados a diferentes formatos."""

    SUPPORTED_FORMATS = ["csv", "xlsx", "json"]

    def __init__(self):
        logger.info("DataLoader inicializado")

    def save_results(
        self,
        results: List[dict],
        output_path: Path,
        format: str = "csv",
        filename: Optional[str] = None,
    ) -> Path:
        if format not in self.SUPPORTED_FORMATS:
            raise ValueError(
                f"Formato no soportado: {format}. Opciones: {self.SUPPORTED_FORMATS}"
            )

        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"results_{timestamp}.{format}"

        output_file = output_path / filename
        df = pd.DataFrame(results)

        logger.info(f"Guardando {len(results)} registros en {format.upper()}...")

        try:
            if format == "csv":
                df.to_csv(output_file, index=False, encoding="utf-8")
            elif format == "xlsx":
                df.to_excel(output_file, index=False, sheet_name="Registros")
            elif format == "json":
                df.to_json(output_file, orient="records", force_ascii=False, indent=2)

            logger.info(f"Archivo guardado: {output_file}")
            return output_file
        except Exception as e:
            logger.error(f"Error guardando archivo: {e}")
            raise

    def save_excel_sheets(
        self,
        sheets: dict[str, List[dict]],
        output_path: Path,
        filename: Optional[str] = None,
    ) -> Path:
        """Guarda multiples hojas en un mismo archivo Excel."""
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"results_{timestamp}.xlsx"

        output_file = output_path / filename

        try:
            with pd.ExcelWriter(output_file) as writer:
                for sheet_name, rows in sheets.items():
                    df = pd.DataFrame(rows)
                    df.to_excel(writer, index=False, sheet_name=sheet_name)

            logger.info(f"Archivo Excel guardado: {output_file}")
            return output_file
        except Exception as e:
            logger.error(f"Error guardando workbook Excel: {e}")
            raise

    @staticmethod
    def validate_data(results: List[dict], required_columns: Optional[list] = None) -> bool:
        if not results:
            logger.warning("No hay resultados para validar")
            return False

        if required_columns:
            for record in results:
                for col in required_columns:
                    if col not in record:
                        logger.error(f"Columna faltante: {col}")
                        return False

        logger.info(f"Validacion exitosa: {len(results)} registros")
        return True
