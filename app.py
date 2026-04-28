"""Interfaz Streamlit con estilo dashboard para ejecutar el pipeline ETL por lotes."""

from __future__ import annotations

import html
import re
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from src.config import OCR_LANGUAGE
from src.main import PDFScoreProcessor
from src.nlp.analyzer import SentimentAnalyzer
from src.nlp.lexicon import CONECTORES, NEGATIVOS, POSITIVOS

SUPPORTED_EXTENSIONS = ["pdf", "png", "jpg", "jpeg", "bmp", "tif", "tiff", "webp"]
SHEET_NAMES = ["CAPACITACIONES", "RELATOR_EVALUACION", "COMENTARIOS"]


def format_file_size(size_bytes: int) -> str:
    """Formatea tamano de archivo a una unidad legible."""
    if size_bytes < 1024:
        return f"{size_bytes}B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f}KB"
    return f"{size_bytes / (1024 * 1024):.1f}MB"

def ensure_upload_state() -> None:
    """Inicializa el estado local de archivos cargados en la app."""
    st.session_state.setdefault("upload_items", [])
    st.session_state.setdefault("upload_nonce", 0)


def inject_dashboard_css() -> None:
    """Aplica una capa visual simple para dar estilo de dashboard operativo."""
    st.markdown(
        """
        <style>
            :root {
                --bg-main: #0F172A;
                --bg-sidebar: #020617;
                --bg-card: #111827;
                --border: rgba(148, 163, 184, 0.18);
                --text-main: #E5E7EB;
                --text-secondary: #9CA3AF;
                --accent-green: #22C55E;
                --accent-blue: #3B82F6;
                --accent-amber: #F59E0B;
                --accent-red: #EF4444;
            }

            .stApp {
                background: linear-gradient(180deg, #0B1220 0%, var(--bg-main) 100%);
                color: var(--text-main);
            }

            section[data-testid="stSidebar"] {
                background: var(--bg-sidebar);
                border-right: 1px solid rgba(59, 130, 246, 0.12);
            }

            section[data-testid="stSidebar"] * {
                color: var(--text-main);
            }

            .main .block-container {
                padding-top: 2rem;
                padding-bottom: 2.5rem;
            }

            h1, h2, h3, h4, h5, h6, p, li, label, span {
                color: var(--text-main);
            }

            .dashboard-hero {
                margin-bottom: 1.6rem;
                padding-top: 0.2rem;
                padding-bottom: 0.4rem;
            }

            .dashboard-tag {
                display: inline-block;
                background: rgba(59, 130, 246, 0.12);
                border: 1px solid rgba(59, 130, 246, 0.18);
                color: var(--accent-blue);
                font-size: 0.76rem;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                font-weight: 700;
                padding: 0.35rem 0.65rem;
                border-radius: 999px;
                margin-bottom: 0.7rem;
            }

            .dashboard-title {
                font-size: 2rem;
                font-weight: 700;
                line-height: 1.1;
                margin: 0;
                color: var(--text-main);
                letter-spacing: -0.02em;
            }

            .dashboard-subtitle {
                color: var(--text-secondary);
                margin-top: 0.75rem;
                margin-bottom: 0;
                font-size: 1rem;
                max-width: 1100px;
                text-align: justify;
                line-height: 1.65;
            }

            .sidebar-brand {
                background: linear-gradient(180deg, rgba(59, 130, 246, 0.14), rgba(15, 23, 42, 0.0));
                border: 1px solid rgba(59, 130, 246, 0.18);
                border-radius: 16px;
                padding: 1rem 1rem 0.9rem 1rem;
                margin-bottom: 1rem;
            }

            .sidebar-brand-title {
                font-size: 1.05rem;
                font-weight: 700;
                margin: 0;
                color: var(--text-main);
            }

            .sidebar-brand-subtitle {
                font-size: 0.86rem;
                color: var(--text-secondary);
                margin-top: 0.35rem;
                margin-bottom: 0;
            }

            .section-card {
                background: rgba(17, 24, 39, 0.88);
                border: 1px solid var(--border);
                border-radius: 18px;
                padding: 1.2rem 1.2rem 0.8rem 1.2rem;
                margin-bottom: 1rem;
                box-shadow: 0 18px 40px rgba(2, 6, 23, 0.22);
            }

            .section-kicker {
                display: inline-block;
                background: rgba(59, 130, 246, 0.12);
                border: 1px solid rgba(59, 130, 246, 0.18);
                color: var(--accent-blue);
                font-size: 0.76rem;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                font-weight: 700;
                padding: 0.3rem 0.6rem;
                border-radius: 999px;
                margin-bottom: 0.45rem;
            }

            .section-title {
                font-size: 1.2rem;
                font-weight: 700;
                margin-bottom: 0.35rem;
            }

            .section-body {
                color: var(--text-secondary);
                font-size: 0.96rem;
                line-height: 1.55;
            }

            .section-intro {
                margin-bottom: 0.9rem;
            }

            .narrative-block {
                margin-bottom: 1.25rem;
            }

            .narrative-title {
                font-size: 1.15rem;
                font-weight: 700;
                color: var(--text-main);
                margin-bottom: 0.35rem;
            }

            .section-main-title {
                font-size: 2.7rem;
                font-weight: 700;
                color: var(--text-main);
                line-height: 1.08;
                letter-spacing: -0.02em;
                margin-bottom: 0.8rem;
                max-width: 1100px;
            }

            .narrative-text {
                color: var(--text-secondary);
                font-size: 0.98rem;
                line-height: 1.65;
                max-width: 980px;
                text-align: justify;
            }

            .feature-card {
                background: rgba(17, 24, 39, 0.88);
                border: 1px solid var(--border);
                border-radius: 18px;
                padding: 1.4rem 1rem 1.1rem 1rem;
                text-align: center;
                min-height: 210px;
                box-shadow: 0 18px 40px rgba(2, 6, 23, 0.18);
            }

            .feature-emoji {
                font-size: 1.7rem;
                margin-bottom: 0.7rem;
            }

            .feature-title {
                font-size: 1.05rem;
                font-weight: 700;
                color: var(--text-main);
                margin-bottom: 0.45rem;
            }

            .feature-text {
                color: var(--text-secondary);
                font-size: 0.93rem;
                line-height: 1.55;
            }

            .flow-card {
                background: rgba(17, 24, 39, 0.88);
                border: 1px solid var(--border);
                border-radius: 18px;
                padding: 1.15rem 1rem;
                text-align: center;
                min-height: 130px;
            }

            .flow-title {
                color: var(--accent-blue);
                font-size: 0.8rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin-bottom: 0.65rem;
            }

            .flow-main {
                color: var(--text-main);
                font-size: 1.02rem;
                font-weight: 600;
                line-height: 1.5;
            }

            .console-box {
                background: #020617;
                color: #E2E8F0;
                border: 1px solid rgba(59, 130, 246, 0.18);
                border-radius: 14px;
                padding: 1rem;
                font-family: Consolas, "Courier New", monospace;
                font-size: 0.95rem;
                line-height: 1.6;
                white-space: pre-wrap;
            }

            .tag-row {
                display: flex;
                gap: 0.5rem;
                flex-wrap: wrap;
                margin-top: 0.6rem;
            }

            .tag {
                background: rgba(59, 130, 246, 0.14);
                border: 1px solid rgba(59, 130, 246, 0.18);
                color: #BFDBFE;
                padding: 0.25rem 0.6rem;
                border-radius: 999px;
                font-size: 0.82rem;
            }

            .connector-tag {
                background: rgba(245, 158, 11, 0.12);
                border: 1px solid rgba(245, 158, 11, 0.18);
                color: #FCD34D;
            }

            .example-box {
                background: rgba(17, 24, 39, 0.88);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 1rem 1rem 0.9rem 1rem;
                height: 100%;
                margin-bottom: 1.1rem;
            }

            .example-label {
                color: var(--accent-blue);
                font-size: 0.76rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
                margin-bottom: 0.5rem;
            }

            .example-insight {
                margin-top: 1rem;
                padding-top: 0.85rem;
                border-top: 1px solid rgba(148, 163, 184, 0.16);
                color: var(--text-secondary);
                font-size: 0.94rem;
                line-height: 1.6;
            }

            .flow-stage {
                margin-bottom: 1.75rem;
            }

            .upload-callout {
                background: rgba(17, 24, 39, 0.72);
                border: 1px dashed rgba(59, 130, 246, 0.28);
                border-radius: 18px;
                padding: 1rem 1.1rem;
                margin-bottom: 1rem;
                text-align: center;
                color: var(--text-secondary);
                font-size: 0.98rem;
                line-height: 1.6;
            }

            .result-placeholder {
                background: rgba(17, 24, 39, 0.72);
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 18px;
                padding: 1.2rem 1.2rem 1rem 1.2rem;
                margin-top: 1rem;
            }

            .result-placeholder-title {
                color: var(--text-main);
                font-size: 1.1rem;
                font-weight: 700;
                margin-bottom: 0.35rem;
            }

            .result-placeholder-text {
                color: var(--text-secondary);
                font-size: 0.95rem;
                line-height: 1.6;
            }

            .execution-hero {
                margin-bottom: 1.5rem;
            }

            .execution-title {
                font-size: 2.35rem;
                font-weight: 700;
                line-height: 1.08;
                letter-spacing: -0.02em;
                margin-bottom: 0.65rem;
                color: var(--text-main);
            }

            .execution-subtitle {
                color: var(--text-secondary);
                font-size: 1rem;
                line-height: 1.65;
                max-width: 980px;
            }

            .step-card {
                background: rgba(17, 24, 39, 0.88);
                border: 1px solid var(--border);
                border-radius: 18px;
                padding: 1.15rem 1rem 1rem 1rem;
                min-height: 170px;
                text-align: center;
            }

            .step-icon {
                font-size: 1.7rem;
                margin-bottom: 0.65rem;
            }

            .step-title {
                font-size: 1.08rem;
                font-weight: 700;
                margin-bottom: 0.4rem;
                color: var(--text-main);
            }

            .step-text {
                color: var(--text-secondary);
                font-size: 0.93rem;
                line-height: 1.55;
            }

            .step-arrow {
                display: flex;
                align-items: center;
                justify-content: center;
                height: 100%;
                color: rgba(59, 130, 246, 0.72);
                font-size: 1.5rem;
                font-weight: 700;
            }

            .upload-summary-card {
                background: rgba(17, 24, 39, 0.88);
                border: 1px solid var(--border);
                border-radius: 20px;
                padding: 1.2rem;
                min-height: 100%;
            }

            .summary-title {
                color: var(--text-main);
                font-size: 1.05rem;
                font-weight: 700;
                margin-bottom: 0.75rem;
            }

            .summary-list {
                margin-top: 0.9rem;
                display: flex;
                flex-direction: column;
                gap: 0.55rem;
            }

            .summary-action {
                margin-top: 1rem;
            }

            .upload-state-note {
                color: var(--text-secondary);
                font-size: 0.95rem;
                line-height: 1.55;
                margin-top: 0.9rem;
                margin-bottom: 0.7rem;
            }

            .files-header {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 1rem;
                margin-top: 1rem;
                margin-bottom: 0.8rem;
            }

            .files-title {
                color: var(--text-main);
                font-size: 1.05rem;
                font-weight: 700;
            }

            .st-key-uploaded-files-panel {
                background: rgba(15, 23, 42, 0.7);
                border: 1px solid rgba(148, 163, 184, 0.14);
                border-radius: 18px;
                padding: 0.35rem 0.45rem 0.25rem 0.45rem;
                box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.03);
                margin-bottom: 0.5rem;
            }

            .st-key-uploaded-files-panel [data-testid="stVerticalBlock"] {
                gap: 0;
            }

            .st-key-uploaded-files-panel [data-testid="stVerticalBlock"]::-webkit-scrollbar {
                width: 9px;
            }

            .st-key-uploaded-files-panel [data-testid="stVerticalBlock"]::-webkit-scrollbar-track {
                background: transparent;
            }

            .st-key-uploaded-files-panel [data-testid="stVerticalBlock"]::-webkit-scrollbar-thumb {
                background: rgba(148, 163, 184, 0.24);
                border-radius: 999px;
                border: 2px solid transparent;
                background-clip: padding-box;
            }

            [class*="st-key-upload-row-"] {
                border-top: 1px solid rgba(148, 163, 184, 0.1);
                transition: background 0.2s ease;
                border-radius: 12px;
            }

            .st-key-upload-row-first {
                border-top: none;
            }

            [class*="st-key-upload-row-"]:hover {
                background: rgba(30, 41, 59, 0.62);
            }

            [class*="st-key-upload-row-"] [data-testid="stHorizontalBlock"] {
                align-items: center;
                gap: 0.25rem;
            }

            [class*="st-key-upload-row-"] [data-testid="column"] {
                display: flex;
                align-items: center;
            }

            [class*="st-key-upload-row-"] [data-testid="column"]:first-child {
                min-width: 0;
            }

            .file-row-main {
                display: flex;
                align-items: center;
                gap: 0.8rem;
                min-width: 0;
                width: 100%;
                padding: 0.78rem 0.3rem;
            }

            .file-icon {
                width: 32px;
                height: 32px;
                border-radius: 10px;
                display: flex;
                align-items: center;
                justify-content: center;
                background: rgba(59, 130, 246, 0.14);
                color: #BFDBFE;
                font-size: 0.96rem;
                flex-shrink: 0;
            }

            .file-meta {
                display: flex;
                align-items: baseline;
                gap: 0.55rem;
                min-width: 0;
                flex: 1;
            }

            .file-name {
                color: var(--text-main);
                font-size: 0.93rem;
                font-weight: 600;
                line-height: 1.35;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }

            .file-size {
                color: var(--text-secondary);
                font-size: 0.8rem;
                white-space: nowrap;
                flex-shrink: 0;
            }

            .file-row-action {
                display: flex;
                justify-content: flex-end;
                width: 100%;
                padding-right: 0.15rem;
            }

            .file-row-action .stButton {
                width: auto;
            }

            .file-row-action .stButton > button {
                min-width: 2rem;
                width: 2rem;
                height: 2rem;
                padding: 0;
                border: none;
                border-radius: 999px;
                background: transparent;
                color: rgba(229, 231, 235, 0.72);
                box-shadow: none;
                transition: transform 0.18s ease, opacity 0.18s ease, background 0.18s ease;
                opacity: 0.82;
            }

            .file-row-action .stButton > button:hover {
                transform: scale(1.08);
                opacity: 1;
                background: rgba(239, 68, 68, 0.14);
                color: #FCA5A5;
            }

            .file-row-action .stButton > button:focus {
                color: #FCA5A5;
                border: none;
                box-shadow: 0 0 0 0.15rem rgba(239, 68, 68, 0.18);
            }

            @media (max-width: 640px) {
                .file-row-main {
                    gap: 0.65rem;
                }

                .file-meta {
                    flex-direction: column;
                    align-items: flex-start;
                    gap: 0.16rem;
                }

                .file-size {
                    font-size: 0.76rem;
                }
            }

            .summary-file {
                border: 1px solid rgba(148, 163, 184, 0.12);
                background: rgba(15, 23, 42, 0.55);
                border-radius: 12px;
                padding: 0.6rem 0.7rem;
                color: var(--text-secondary);
                font-size: 0.92rem;
            }

            .empty-flow-state {
                background: rgba(17, 24, 39, 0.72);
                border: 1px solid rgba(148, 163, 184, 0.16);
                border-radius: 18px;
                padding: 1.2rem 1.2rem 1rem 1.2rem;
                margin-bottom: 1rem;
            }

            .empty-flow-title {
                color: var(--text-main);
                font-size: 1.1rem;
                font-weight: 700;
                margin-bottom: 0.4rem;
            }

            .empty-flow-text {
                color: var(--text-secondary);
                font-size: 0.95rem;
                line-height: 1.6;
            }

            .highlight-positive {
                color: #86EFAC;
                font-weight: 700;
            }

            .highlight-negative {
                color: #FCA5A5;
                font-weight: 700;
            }

            .trace-note {
                color: var(--text-secondary);
                font-size: 0.94rem;
                line-height: 1.6;
                margin-bottom: 0.8rem;
            }

            .stMetric {
                background: rgba(17, 24, 39, 0.88);
                border: 1px solid var(--border);
                border-radius: 16px;
                padding: 0.65rem 0.75rem;
            }

            .stMetric label {
                color: var(--text-secondary) !important;
            }

            .stMetric [data-testid="stMetricValue"] {
                color: var(--text-main);
            }

            div[data-testid="stDataFrame"] {
                border: 1px solid var(--border);
                border-radius: 16px;
                overflow: hidden;
            }

            .stButton > button, .stDownloadButton > button {
                border-radius: 12px;
                border: 1px solid rgba(59, 130, 246, 0.2);
                font-weight: 600;
                padding-top: 0.85rem;
                padding-bottom: 0.85rem;
            }

            .stButton > button[kind="primary"] {
                background: linear-gradient(90deg, var(--accent-blue), #2563EB);
                color: white;
            }

            div[data-testid="stFileUploader"] {
                position: relative;
                min-height: 280px;
                border-radius: 22px;
                border: 1px dashed rgba(59, 130, 246, 0.28);
                background: linear-gradient(180deg, rgba(17, 24, 39, 0.9), rgba(15, 23, 42, 0.82));
                overflow: hidden;
                transition: border-color 0.2s ease, box-shadow 0.2s ease, background 0.2s ease, transform 0.2s ease;
            }

            div[data-testid="stFileUploader"]:hover,
            div[data-testid="stFileUploader"]:focus-within {
                background: linear-gradient(180deg, rgba(30, 41, 59, 0.95), rgba(15, 23, 42, 0.88));
                border-color: rgba(59, 130, 246, 0.55);
                box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.12), 0 18px 40px rgba(2, 6, 23, 0.24);
                transform: translateY(-1px);
            }

            div[data-testid="stFileUploader"]::before {
                content: "Arrastra tus archivos aqui\\Ao haz clic para seleccionar";
                white-space: pre-wrap;
                position: absolute;
                inset: 0;
                display: flex;
                align-items: center;
                justify-content: center;
                text-align: center;
                padding: 1.25rem;
                color: var(--text-main);
                font-size: 1.24rem;
                font-weight: 700;
                line-height: 1.85;
                letter-spacing: -0.01em;
                z-index: 1;
                pointer-events: none;
            }

            div[data-testid="stFileUploader"] > section {
                position: absolute;
                inset: 0;
                padding: 0;
                background: transparent;
                border: none;
                z-index: 2;
            }

            div[data-testid="stFileUploader"] button {
                position: absolute !important;
                inset: 0;
                width: 100%;
                height: 100%;
                opacity: 0;
                cursor: pointer;
                z-index: 3;
            }

            div[data-testid="stFileUploader"] small,
            div[data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] {
                opacity: 0;
                pointer-events: none;
            }

            .metric-positive {
                border-left: 4px solid var(--accent-green);
            }

            .metric-mixed {
                border-left: 4px solid var(--accent-amber);
            }

            .metric-negative {
                border-left: 4px solid var(--accent-red);
            }

            .sidebar-note {
                color: var(--text-secondary);
                font-size: 0.86rem;
                line-height: 1.5;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def save_uploaded_files(uploaded_files, input_dir: Path) -> int:
    """Guarda los archivos subidos en un directorio temporal de entrada."""
    saved_count = 0

    for uploaded_file in uploaded_files:
        if isinstance(uploaded_file, dict):
            target_path = input_dir / uploaded_file["name"]
            target_path.write_bytes(uploaded_file["content"])
        else:
            target_path = input_dir / uploaded_file.name
            target_path.write_bytes(uploaded_file.getbuffer())
        saved_count += 1

    return saved_count


def get_uploaded_filename(uploaded_file) -> str:
    """Obtiene el nombre del archivo desde UploadedFile o dict interno."""
    if isinstance(uploaded_file, dict):
        return str(uploaded_file["name"])
    return str(uploaded_file.name)


def load_output_sheets(excel_path: Path) -> dict[str, pd.DataFrame]:
    """Carga las hojas principales del Excel generado."""
    sheets = {}
    for sheet_name in SHEET_NAMES:
        sheets[sheet_name] = pd.read_excel(excel_path, sheet_name=sheet_name)
    return sheets


def build_capacitaciones_display(sheets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Construye una vista enriquecida para la tabla CAPACITACIONES."""
    capacitaciones_df = sheets.get("CAPACITACIONES", pd.DataFrame()).copy()
    comentarios_df = sheets.get("COMENTARIOS", pd.DataFrame()).copy()

    if capacitaciones_df.empty:
        return capacitaciones_df

    if not comentarios_df.empty:
        comment_fields = ["capacitacion_id", "insight", "temas", "score_comentario_escala"]
        available_fields = [field for field in comment_fields if field in comentarios_df.columns]
        if available_fields:
            capacitaciones_df = capacitaciones_df.merge(
                comentarios_df[available_fields],
                on="capacitacion_id",
                how="left",
            )

    preferred_order = [
        "capacitacion_id",
        "documento_origen",
        "nombre_evento",
        "fecha",
        "relator",
        "score_eval",
        "score_nlp",
        "score_nlp_escala",
        "score_final",
        "nivel",
        "insight",
        "temas",
    ]
    ordered_columns = [column for column in preferred_order if column in capacitaciones_df.columns]
    remaining_columns = [column for column in capacitaciones_df.columns if column not in ordered_columns]
    return capacitaciones_df[ordered_columns + remaining_columns]


def run_pipeline_for_uploads(uploaded_files) -> dict:
    """Ejecuta el pipeline actual sobre todos los archivos subidos."""
    with tempfile.TemporaryDirectory(prefix="etl_streamlit_") as temp_dir:
        temp_root = Path(temp_dir)
        input_dir = temp_root / "input"
        output_dir = temp_root / "output"
        input_dir.mkdir(parents=True, exist_ok=True)
        output_dir.mkdir(parents=True, exist_ok=True)

        uploaded_count = save_uploaded_files(uploaded_files, input_dir)

        processor = PDFScoreProcessor(apply_nlp=True)
        processor.ocr.language = OCR_LANGUAGE
        result = processor.process_pdf_folder(
            input_path=input_dir,
            output_path=output_dir,
            output_format="xlsx",
        )

        if result.get("status") != "success":
            return {
                "status": result.get("status", "error"),
                "uploaded_count": uploaded_count,
                "processed_count": 0,
                "uploaded_names": [get_uploaded_filename(uploaded_file) for uploaded_file in uploaded_files],
                "sheets": {},
                "excel_name": None,
                "excel_bytes": None,
            }

        excel_path = Path(result["output_file"])
        sheets = load_output_sheets(excel_path)
        excel_bytes = excel_path.read_bytes()

        return {
            "status": "success",
            "uploaded_count": uploaded_count,
            "processed_count": result.get("count", 0),
            "uploaded_names": [get_uploaded_filename(uploaded_file) for uploaded_file in uploaded_files],
            "sheets": sheets,
            "capacitaciones_display": build_capacitaciones_display(sheets),
            "excel_name": excel_path.name,
            "excel_bytes": excel_bytes,
        }


def render_card_intro(kicker: str, title: str, body: str) -> None:
    """Renderiza un encabezado corto dentro de una tarjeta."""
    st.markdown(
        f"""
        <div class="section-card">
            <div class="section-kicker">{kicker}</div>
            <div class="section-title">{title}</div>
            <div class="section-body">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_intro(kicker: str, title: str, body: str) -> None:
    """Renderiza un encabezado corto sin contenedor tipo tarjeta."""
    st.markdown(
        f"""
        <div class="section-intro">
            <div class="section-kicker">{kicker}</div>
            <div class="section-title">{title}</div>
            <div class="section-body">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero(show_tag: bool = True) -> None:
    """Renderiza el encabezado principal tipo producto."""
    tag_html = '<div class="dashboard-tag">Dashboard ETL / Analitica Documental</div>' if show_tag else ""
    st.markdown(
        f"""
        <div class="dashboard-hero">
            {tag_html}
            <h1 class="dashboard-title">De formularios fisicos a decisiones basadas en datos</h1>
            <p class="dashboard-subtitle">
                Procesa evaluaciones escaneadas y transforma comentarios en insights claros y medibles.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> str:
    """Muestra identidad visual y navegacion principal en el sidebar."""
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand">
                <p class="sidebar-brand-title">Analisis de Capacitaciones</p>
                <p class="sidebar-brand-subtitle">
                    Convierte evaluaciones fisicas en datos analizables.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        navigation = st.radio(
            "Navegacion",
            options=["Contexto", "NLP", "Ejecucion"],
            label_visibility="collapsed",
        )
        st.markdown(
            f"""
            <div class="section-card" style="padding: 0.9rem 1rem;">
                <div class="section-kicker">Motor activo</div>
                <div class="section-title" style="font-size: 1rem;">OCR y NLP configurados</div>
                <div class="sidebar-note">
                    Idioma OCR actual: <strong>{OCR_LANGUAGE}</strong><br/>
                    La interfaz cambia presentacion, no procesamiento.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    return navigation


def render_context_section() -> None:
    """Muestra el contexto del problema y el flujo general del sistema."""
    st.markdown(
        """
        <div class="narrative-block" style="margin-bottom: 1.7rem;">
            <div class="section-kicker">Contexto</div>
            <div class="section-title" style="font-size: 2rem; margin-bottom: 0.6rem;">
                Evaluaciones fisicas convertidas en datos analizables
            </div>
            <div class="narrative-text" style="max-width: 1100px;">
                Este sistema procesa formularios de capacitacion escaneados o digitalizados, extrae su informacion clave y genera una base estructurada para analisis, evitando transcripcion manual y reduciendo errores humanos.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    feature_cards = [
        (
            "✔️",
            "Que hace",
            "Lee formularios de evaluacion de capacitaciones y transforma su contenido en datos claros, comparables y reutilizables.",
        ),
        (
            "📥",
            "Que recibe",
            "Formularios fisicos, PDFs o imagenes escaneadas que contienen metadatos, evaluacion tabular y observaciones escritas.",
        ),
        (
            "⚙️",
            "Que procesa",
            "Datos generales del evento, evaluacion del relator y comentarios de participantes para generar lectura operativa del curso.",
        ),
        (
            "📤",
            "Que entrega",
            "Un Excel estructurado con capacitaciones, evaluacion y comentarios, listo para revision, segmentacion y uso en Power BI.",
        ),
    ]

    feature_columns = st.columns(4)
    for column, (emoji, title, text) in zip(feature_columns, feature_cards):
        with column:
            st.markdown(
                f"""
                <div class="feature-card">
                    <div class="feature-emoji">{emoji}</div>
                    <div class="feature-title">{title}</div>
                    <div class="feature-text">{text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()

    st.markdown(
        """
        <div class="narrative-block" style="margin-bottom: 1rem;">
            <div class="section-kicker">Flujo del sistema</div>
            <div class="section-title">Del formulario fisico al dataset final</div>
            <div class="narrative-text" style="max-width: 980px;">
                El proceso mantiene una ruta simple y trazable para convertir documentos en informacion util para analisis.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    flow_columns = st.columns(3)
    flow_steps = [
        ("Entrada", "📥 Formularios escaneados o PDFs"),
        ("Proceso", "⚙️ OCR -> Parser -> NLP -> Scoring"),
        ("Salida", "📤 Dataset en Excel con hojas de capacitaciones, evaluacion y comentarios"),
    ]

    for column, (title, text) in zip(flow_columns, flow_steps):
        with column:
            st.markdown(
                f"""
                <div class="flow-card">
                    <div class="flow-title">{title}</div>
                    <div class="flow-main">{text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def build_lexicon_dataframe() -> pd.DataFrame:
    """Construye una tabla simple para mostrar el diccionario lexico."""
    rows = []
    for entry in POSITIVOS:
        rows.append(
            {
                "pattern": entry["pattern"],
                "tipo": "positivo",
                "peso": entry["peso"],
                "tema": entry["tema"],
            }
        )
    for entry in NEGATIVOS:
        rows.append(
            {
                "pattern": entry["pattern"],
                "tipo": "negativo",
                "peso": entry["peso"],
                "tema": entry["tema"],
            }
        )
    return pd.DataFrame(rows)


def build_connector_dataframe() -> pd.DataFrame:
    """Construye una tabla simple de conectores."""
    return pd.DataFrame([{"pattern": entry["pattern"]} for entry in CONECTORES])


def filter_lexicon(df: pd.DataFrame) -> pd.DataFrame:
    """Filtra el diccionario por tipo para hacerlo mas legible."""
    if df.empty:
        return df

    selected_type = st.selectbox(
        "Filtrar diccionario",
        options=["Todos", "Positivo", "Negativo"],
        index=0,
        key="lexicon_type_filter",
    )

    if selected_type == "Todos":
        return df

    return df[df["tipo"] == selected_type.lower()]


def render_connector_tags() -> None:
    """Renderiza conectores como tags simples."""
    tags = "".join(
        f'<span class="tag connector-tag">{entry["pattern"]}</span>'
        for entry in CONECTORES
    )
    st.markdown(f'<div class="tag-row">{tags}</div>', unsafe_allow_html=True)


def highlight_comment(comment: str, matches: list[dict]) -> str:
    """Resalta patrones detectados dentro del comentario para visualizacion."""
    escaped_comment = html.escape(comment)
    if not matches:
        return escaped_comment

    ordered_matches = sorted(
        matches,
        key=lambda match: len(str(match.get("pattern", ""))),
        reverse=True,
    )

    for match in ordered_matches:
        pattern = str(match.get("pattern", "")).strip()
        if not pattern:
            continue
        css_class = "highlight-positive" if float(match.get("peso", 0)) > 0 else "highlight-negative"
        regex = re.compile(re.escape(pattern), re.IGNORECASE)
        escaped_comment = regex.sub(
            lambda item: f'<span class="{css_class}">{item.group(0)}</span>',
            escaped_comment,
        )

    return escaped_comment


def build_trace_summary(analysis: dict) -> str:
    """Construye una explicacion simple del razonamiento del modelo."""
    matches = analysis.get("matches", [])
    if not matches:
        return (
            "El sistema no detecto patrones relevantes en este comentario, por lo que la lectura se mantiene neutral "
            "y sin una conclusion marcada."
        )

    positive_matches = [match for match in matches if float(match.get("peso", 0)) > 0]
    negative_matches = [match for match in matches if float(match.get("peso", 0)) < 0]
    themes = analysis.get("temas", [])

    parts = [f"El sistema detecto {len(matches)} patrones relevantes en el comentario."]

    if positive_matches:
        positive_text = ", ".join(str(match.get("pattern", "")) for match in positive_matches[:3])
        parts.append(
            f"Entre las señales positivas aparecen {positive_text}, lo que empuja el score hacia una lectura favorable."
        )

    if negative_matches:
        negative_text = ", ".join(str(match.get("pattern", "")) for match in negative_matches[:3])
        parts.append(
            f"Tambien se identificaron observaciones como {negative_text}, que reducen el puntaje por su peso dentro del analisis."
        )

    if themes:
        theme_text = ", ".join(themes[:2])
        parts.append(f"El impacto principal se concentra en {theme_text}.")

    parts.append(
        f"Como resultado, la conclusion final es {analysis.get('tipo', 'indefinida')} con un score de {analysis.get('score_nlp', 0)} sobre 100."
    )

    return " ".join(parts)


def get_nlp_example(processing_result: dict | None) -> tuple[str, dict]:
    """Obtiene un comentario real si existe; si no, usa uno de demostracion."""
    analyzer = SentimentAnalyzer()

    if processing_result:
        comentarios_df = processing_result.get("sheets", {}).get("COMENTARIOS", pd.DataFrame())
        if not comentarios_df.empty and "comentario" in comentarios_df.columns:
            valid_comments = comentarios_df["comentario"].dropna().astype(str)
            valid_comments = valid_comments[valid_comments.str.strip() != ""]
            if not valid_comments.empty:
                comment = valid_comments.iloc[0]
                return comment, analyzer.analyze(comment)

    sample_comment = "La capacitacion fue buena, pero falto practica y el curso fue muy largo."
    return sample_comment, analyzer.analyze(sample_comment)


def render_nlp_section(processing_result: dict | None) -> None:
    """Explica como funciona el NLP con un ejemplo interpretable."""
    st.markdown(
        """
        <div class="narrative-block" style="margin-top: 0.2rem;">
            <div class="section-kicker">Analisis de sentimiento</div>
            <div class="section-main-title">¿Como interpreta el sistema los comentarios?</div>
            <div class="narrative-text">
                En lugar de usar un modelo pesado, el sistema busca frases relevantes, detecta contraste entre ideas y convierte el comentario en una lectura explicable para negocio.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    top_cols = st.columns(3)
    with top_cols[0]:
        render_card_intro(
            "Motor NLP",
            "Lectura basada<br/>en reglas",
            "Prioriza frases completas y convierte comentarios<br/>en señales claras para analisis de capacitaciones.",
        )
    with top_cols[1]:
        render_card_intro(
            "Pipeline",
            "Comentario -> score<br/>-> clasificacion",
            "Trabaja solo sobre el comentario extraido y transforma<br/>texto libre en score, tipo e interpretacion.",
        )
    with top_cols[2]:
        render_card_intro(
            "Insight",
            "Conclusion breve<br/>y accionable",
            "Resume el tono general del comentario y destaca los<br/>temas que mas influyen en la lectura final.",
        )

    comment, analysis = get_nlp_example(processing_result)

    st.divider()
    st.markdown(
        """
        <div class="section-kicker">Diccionario</div>
        <div class="narrative-title">Base lexico-reglada del analisis</div>
        <div class="narrative-text">
            El sistema usa un diccionario lexico para asignar peso a frases detectadas en comentarios.
        </div>
        """,
        unsafe_allow_html=True,
    )

    lexicon_col, connector_col = st.columns([2, 1])
    with lexicon_col:
        lexicon_df = build_lexicon_dataframe()[["pattern", "tipo", "peso", "tema"]]
        filtered_df = filter_lexicon(lexicon_df)
        st.dataframe(filtered_df, use_container_width=True, hide_index=True, height=320)
    with connector_col:
        st.markdown(
            """
            <div class="narrative-title">Conectores de contraste</div>
            <div class="narrative-text">
                Palabras como "pero" o "sin embargo" ayudan a dar mas peso a la parte critica del comentario.
            </div>
            """,
            unsafe_allow_html=True,
        )
        render_connector_tags()

    st.divider()
    st.markdown(
        """
        <div class="section-kicker">Trazabilidad</div>
        <div class="narrative-title">Score auditable y facil de revisar</div>
        <div class="trace-note">
            Cada comentario conserva las coincidencias que activaron el score. Eso permite revisar por que el sistema interpreto el texto de cierta manera.
        </div>
        """,
        unsafe_allow_html=True,
    )
    matches_df = pd.DataFrame(analysis.get("matches", []))
    if matches_df.empty:
        st.info("No se detectaron matches en este comentario.")
    else:
        st.dataframe(matches_df, use_container_width=True, hide_index=True, height=240)

    if st.button("Ver interpretación", key="toggle_nlp_matches"):
        st.session_state["show_nlp_matches"] = not st.session_state.get("show_nlp_matches", False)

    if st.session_state.get("show_nlp_matches", False):
        st.markdown(
            f"""
            <div class="section-card" style="padding: 1rem 1rem 0.9rem 1rem;">
                <div class="section-title" style="font-size: 1rem;">Resumen del razonamiento</div>
                <div class="section-body">{build_trace_summary(analysis)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown(
        """
        <div class="narrative-title">Ejemplo practico</div>
        <div class="narrative-text">
            Estos casos muestran como el sistema distingue comentarios favorables y criticos usando el mismo motor de reglas.
        </div>
        """,
        unsafe_allow_html=True,
    )

    analyzer = SentimentAnalyzer()
    example_cases = [
        ("Caso positivo", "La capacitacion fue excelente, muy clara y bien explicada. Aprendi bastante."),
        ("Caso negativo", "No me gusto la capacitacion, fue muy larga y falto practica."),
    ]

    left_case, _, right_case = st.columns([1, 0.08, 1])
    for column, (label, example_comment) in zip([left_case, right_case], example_cases):
        example_analysis = analyzer.analyze(example_comment)
        highlighted = highlight_comment(example_comment, example_analysis.get("matches", []))
        with column:
            st.markdown(
                f"""
                <div class="example-box">
                    <div class="example-label">{label}</div>
                    <div class="narrative-text" style="margin-bottom: 0.85rem;">{highlighted}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
            metric_cols = st.columns(2)
            metric_cols[0].metric("Score", example_analysis["score_nlp"])
            metric_cols[1].metric("Tipo", example_analysis["tipo"].upper())
            st.markdown(
                f"""
                <div class="example-insight">
                    <strong>Insight:</strong> {example_analysis['insight']}
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_upload_section() -> list:
    """Renderiza la carga de archivos dentro de la seccion operativa."""
    ensure_upload_state()
    upload_items = st.session_state["upload_items"]
    has_files = bool(upload_items)
    dropzone_height = 188 if has_files else 300
    dropzone_text = "+ Agregar mas archivos" if has_files else "Arrastra tus archivos aqui\\Ao haz clic para seleccionar"

    st.markdown(
        f"""
        <style>
            div[data-testid="stFileUploader"] {{
                min-height: {dropzone_height}px;
            }}
            div[data-testid="stFileUploader"]::before {{
                content: "{dropzone_text}";
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    uploader_key = f"execution_uploader_{st.session_state['upload_nonce']}"
    uploaded_files = st.file_uploader(
        "Documentos de entrada",
        type=SUPPORTED_EXTENSIONS,
        accept_multiple_files=True,
        label_visibility="collapsed",
        key=uploader_key,
    )

    if uploaded_files:
        existing_signatures = {
            item["name"].strip().lower(): item
            for item in st.session_state["upload_items"]
        }
        added_count = 0
        duplicate_count = 0

        for uploaded_file in uploaded_files:
            signature = uploaded_file.name.strip().lower()
            if signature in existing_signatures:
                duplicate_count += 1
                continue

            file_content = bytes(uploaded_file.getbuffer())
            st.session_state["upload_items"].append(
                {
                    "name": uploaded_file.name,
                    "size": int(uploaded_file.size),
                    "content": file_content,
                }
            )
            existing_signatures[signature] = st.session_state["upload_items"][-1]
            added_count += 1

        st.session_state["upload_nonce"] += 1
        if duplicate_count:
            st.toast("Este archivo ya fue cargado")
        if added_count:
            st.toast(f"📂 {len(st.session_state['upload_items'])} archivos listos para procesar")
        st.rerun()

    return st.session_state["upload_items"]


def render_uploaded_files_grid(upload_items: list) -> None:
    """Muestra los archivos cargados en una lista compacta con scroll."""
    if not upload_items:
        return

    files_panel = st.container(key="uploaded-files-panel", height=208, border=False)
    for index, item in enumerate(upload_items):
        item_key = item["name"].strip().lower()
        row_key = "upload-row-first" if index == 0 else f"upload-row-{index}"
        row_container = files_panel.container(key=row_key)
        row_cols = row_container.columns([0.92, 0.08], gap="small", vertical_alignment="center")
        with row_cols[0]:
            st.markdown(
                f"""
                <div class="file-row-main">
                    <div class="file-icon">📄</div>
                    <div class="file-meta">
                        <div class="file-name">{html.escape(item["name"])}</div>
                        <div class="file-size">{format_file_size(item["size"])}</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with row_cols[1]:
            st.markdown('<div class="file-row-action">', unsafe_allow_html=True)
            if st.button("✕", key=f"remove_{item_key}", help=f"Eliminar {item['name']}"):
                st.session_state["upload_items"] = [
                    uploaded_item
                    for uploaded_item in st.session_state["upload_items"]
                    if uploaded_item["name"].strip().lower() != item_key
                ]
                st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)


def render_upload_summary(uploaded_files: list) -> None:
    """Muestra un resumen simple de la carga actual."""
    uploaded_count = len(uploaded_files)
    estimated_sheets = uploaded_count * len(SHEET_NAMES)

    st.markdown(
        """
        <div class="upload-summary-card">
            <div class="summary-title">Resumen de carga</div>
            <div class="section-body">Revisa rapidamente lo que entrara a la corrida actual antes de procesar.</div>
            <div style="margin-top: 1rem;"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    metric_cols = st.columns(3)
    metric_cols[0].metric("Archivos cargados", uploaded_count)
    metric_cols[1].metric("Documentos validos", uploaded_count)
    metric_cols[2].metric("Hojas estimadas", estimated_sheets)


def render_summary_metrics(capacitaciones_df: pd.DataFrame, comentarios_df: pd.DataFrame) -> None:
    """Muestra metricas resumen para interpretar mejor la corrida."""
    score_promedio = 0.0
    if not capacitaciones_df.empty and "score_final" in capacitaciones_df.columns:
        score_promedio = round(float(capacitaciones_df["score_final"].fillna(0).mean()), 2)

    sentiments = (
        comentarios_df["sentimiento"].fillna("sin_dato")
        if "sentimiento" in comentarios_df.columns
        else pd.Series(dtype=str)
    )
    positivos = int((sentiments == "positivo").sum())
    mixtos = int((sentiments == "mixto").sum())
    negativos = int((sentiments == "negativo").sum())

    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Documentos procesados", len(capacitaciones_df))
    with col2:
        st.metric("Score promedio", score_promedio)
    with col3:
        st.metric("Positivos", positivos)
    with col4:
        st.metric("Mixtos", mixtos)
    with col5:
        st.metric("Negativos", negativos)


def render_quality_summary(capacitaciones_df: pd.DataFrame) -> None:
    """Muestra un resumen rapido de completitud para validacion."""
    if capacitaciones_df.empty:
        return

    missing_event = int(capacitaciones_df["nombre_evento"].isna().sum()) if "nombre_evento" in capacitaciones_df else 0
    missing_relator = int(capacitaciones_df["relator"].isna().sum()) if "relator" in capacitaciones_df else 0
    low_score = int((capacitaciones_df["score_final"] < 50).sum()) if "score_final" in capacitaciones_df else 0

    render_section_intro(
        "CALIDAD DEL PROCESAMIENTO",
        "Validacion de resultados",
        "Revisa rapidamente campos faltantes y scores atipicamente bajos antes de exportar la corrida.",
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Sin nombre_evento", missing_event)
    with col2:
        st.metric("Sin relator", missing_relator)
    with col3:
        st.metric("Score bajo", low_score)


def render_sheet_block(title: str, df: pd.DataFrame, description: str) -> None:
    """Renderiza una hoja con estilo de panel de datos."""
    render_card_intro("Vista de datos", title, description)
    st.dataframe(df, use_container_width=True, hide_index=True, height=360)
    st.caption(f"{title}: {len(df)} fila(s)")


def render_execution_section() -> None:
    """Renderiza la parte operativa de la app."""
    ensure_upload_state()
    st.markdown(
        """
        <div class="execution-hero">
            <div class="section-kicker">Ejecucion</div>
            <div class="execution-title">Transforma tus evaluaciones en segundos</div>
            <div class="execution-subtitle">
                Carga documentos, procesa automaticamente y obten un Excel listo para analisis.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    flow_cols = st.columns([1, 0.18, 1, 0.18, 1])
    steps = [
        ("📂", "Subir archivos", "Arrastra o selecciona tus evaluaciones"),
        ("⚙️", "Procesamiento automatico", "OCR + NLP trabajan sobre tus documentos"),
        ("📊", "Resultados listos", "Descarga o visualiza la informacion"),
    ]
    step_columns = [flow_cols[0], flow_cols[2], flow_cols[4]]
    arrow_columns = [flow_cols[1], flow_cols[3]]

    for arrow_col in arrow_columns:
        with arrow_col:
            st.markdown('<div class="step-arrow">→</div>', unsafe_allow_html=True)

    for column, (icon, title, text) in zip(step_columns, steps):
        with column:
            st.markdown(
                f"""
                <div class="step-card">
                    <div class="step-icon">{icon}</div>
                    <div class="step-title">{title}</div>
                    <div class="step-text">{text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)

    upload_col, summary_col = st.columns([1.3, 0.9])
    with upload_col:
        uploaded_files = render_upload_section()
        render_uploaded_files_grid(uploaded_files)
    with summary_col:
        render_upload_summary(uploaded_files if uploaded_files else [])
        if uploaded_files:
            if st.button("Limpiar archivos", key="clear_upload_items", use_container_width=True):
                st.session_state["upload_items"] = []
                st.session_state["upload_nonce"] += 1
                st.rerun()
        st.markdown('<div class="summary-action">', unsafe_allow_html=True)
        process_requested = st.button(
            "Procesar archivos",
            type="primary",
            use_container_width=True,
            disabled=not uploaded_files,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)

    if process_requested:
        if not uploaded_files:
            st.warning("Debes subir al menos un archivo para procesar.")
        else:
            with st.spinner("Procesando documentos..."):
                processing_result = run_pipeline_for_uploads(uploaded_files)
            st.session_state["processing_result"] = processing_result

    if "processing_result" not in st.session_state:
        st.markdown(
            """
            <div class="result-placeholder">
                <div class="result-placeholder-title">Resultados de la corrida</div>
                <div class="result-placeholder-text">
                    Aqui se mostraran metricas, resumen y acceso al Excel generado.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    processing_result = st.session_state["processing_result"]
    if processing_result["status"] != "success":
        st.error("No se pudieron procesar los documentos. Revisa el entorno OCR y los archivos subidos.")
        return

    render_results(processing_result)


def render_results(processing_result: dict) -> None:
    """Muestra resultados del procesamiento en bloques compactos y jerarquicos."""

    capacitaciones_df = processing_result["sheets"].get("CAPACITACIONES", pd.DataFrame())
    capacitaciones_display = processing_result.get("capacitaciones_display", capacitaciones_df)
    evaluacion_df = processing_result["sheets"].get("RELATOR_EVALUACION", pd.DataFrame())
    comentarios_df = processing_result["sheets"].get("COMENTARIOS", pd.DataFrame())

    render_section_intro(
        "PROCESAMIENTO ACTUAL",
        "Resumen del procesamiento",
        "Consulta primero los indicadores principales de la corrida antes de revisar el detalle generado.",
    )
    render_summary_metrics(capacitaciones_df, comentarios_df)
    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
    render_quality_summary(capacitaciones_df)
    st.divider()

    st.markdown(
        """
        <div class="narrative-block" style="margin-bottom: 1rem;">
            <div class="section-kicker">Resultados</div>
            <div class="narrative-title">Vista previa de los datos generados</div>
            <div class="narrative-text">
                Explora el contenido antes de exportarlo.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab1, tab2, tab3 = st.tabs(["CAPACITACIONES", "RELATOR_EVALUACION", "COMENTARIOS"])

    with tab1:
        render_sheet_block(
            "CAPACITACIONES",
            capacitaciones_display,
            "Vista maestra por documento procesado, con score final, insight y trazabilidad del origen.",
        )

    with tab2:
        render_sheet_block(
            "RELATOR_EVALUACION",
            evaluacion_df,
            "Detalle de items evaluados y valor detectado en la escala del formulario.",
        )

    with tab3:
        render_sheet_block(
            "COMENTARIOS",
            comentarios_df,
            "Comentarios extraidos con tipo, insight y score individual para analisis interpretativo.",
        )

    action_cols = st.columns(2)
    with action_cols[0]:
        st.download_button(
            label="Descargar Excel generado",
            data=processing_result["excel_bytes"],
            file_name=processing_result["excel_name"],
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with action_cols[1]:
        st.button(
            "Ver en dashboard",
            disabled=True,
            help="Disponible en próxima versión",
            use_container_width=True,
        )


def main() -> None:
    st.set_page_config(page_title="ETL Capacitaciones", page_icon="📊", layout="wide")
    inject_dashboard_css()

    processing_result = st.session_state.get("processing_result")
    navigation = render_sidebar()

    if navigation == "Contexto":
        render_hero(show_tag=True)
        render_context_section()
    elif navigation == "NLP":
        render_nlp_section(processing_result)
    else:
        render_execution_section()


if __name__ == "__main__":
    main()
