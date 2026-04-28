"""Post-procesamiento heuristico y simple para texto OCR."""

import re


DOMAIN_WORD_FIXES = {
    "capacitacién": "capacitación",
    "capacitaci6n": "capacitación",
    "observac1ones": "observaciones",
    "recomendac10nes": "recomendaciones",
    "orientaci6n": "orientación",
    "comunicaci6n": "comunicación",
    "atencion": "atención",
    "practica": "práctica",
    "mas": "más",
    "capacitacion": "capacitación",
}


def _match_replacement_case(source: str, replacement: str) -> str:
    """Ajusta la palabra de reemplazo al patrón básico de mayúsculas del origen."""
    if source.isupper():
        return replacement.upper()
    if source[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement


def apply_basic_normalization(text: str, lowercase: bool = False) -> str:
    """Normaliza espacios y saltos de línea de manera simple."""
    if not text:
        return ""

    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    text = re.sub(r"[ ]{2,}", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    if lowercase:
        text = text.lower()

    return text


def apply_ocr_heuristics(text: str) -> str:
    """Corrige errores OCR frecuentes con reglas pequeñas y explícitas."""
    if not text:
        return ""

    # Errores típicos dentro de palabras.
    text = re.sub(r"(?i)ci6n\b", "ción", text)
    text = re.sub(r"(?i)ci[ée]n\b", "ción", text)
    text = re.sub(r"(?<=[A-Za-zÁÉÍÓÚáéíóúÑñ])0(?=[A-Za-zÁÉÍÓÚáéíóúÑñ])", "o", text)
    text = re.sub(r"(?<=[A-Za-zÁÉÍÓÚáéíóúÑñ])1(?=[A-Za-zÁÉÍÓÚáéíóúÑñ])", "i", text)
    text = re.sub(r"(?<=[A-Za-zÁÉÍÓÚáéíóúÑñ])5(?=[A-Za-zÁÉÍÓÚáéíóúÑñ])", "s", text)
    text = re.sub(r"(?<=[A-Za-zÁÉÍÓÚáéíóúÑñ])6\b", "ó", text)

    for bad_word, good_word in DOMAIN_WORD_FIXES.items():
        pattern = re.compile(rf"(?i)\b{re.escape(bad_word)}\b")
        text = pattern.sub(lambda match: _match_replacement_case(match.group(0), good_word), text)

    return text


def clean_ocr_text(text: str, lowercase: bool = False) -> str:
    """Aplica limpieza básica, heurísticas OCR y limpieza final."""
    text = apply_basic_normalization(text, lowercase=lowercase)
    text = apply_ocr_heuristics(text)
    text = apply_basic_normalization(text, lowercase=lowercase)
    return text
