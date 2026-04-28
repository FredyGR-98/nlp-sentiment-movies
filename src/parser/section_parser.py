"""Parser simple para separar metadatos y comentarios desde texto OCR."""

import re
import unicodedata


METADATA_ALIASES = {
    "nombre_evento": [
        "NOMBRE DEL EVENTO",
        "EVENTO",
        "ACTIVIDAD REALIZADA",
        "NOMBRE ACTIVIDAD",
    ],
    "fecha": [
        "FECHA",
    ],
    "relator": [
        "NOMBRE DEL DOCENTE",
        "DOCENTE",
        "RELATOR",
        "NOMBRE DEL RELATOR",
    ],
}

COMMENT_ALIASES = [
    "OBSERVACIONES Y RECOMENDACIONES",
    "OBSERVACIONES",
    "RECOMENDACIONES",
    "COMENTARIOS",
]

STOP_ALIASES = {
    alias
    for aliases in METADATA_ALIASES.values()
    for alias in aliases
}
STOP_ALIASES.update(COMMENT_ALIASES)


def normalize_text(text: str) -> str:
    """Limpia espacios y saltos de linea sin perder el contenido original."""
    if not text:
        return ""

    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    text = re.sub(r"[ ]{2,}", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_for_matching(text: str) -> str:
    """Crea una version tolerante a OCR para busqueda por etiquetas."""
    if not text:
        return ""

    text = normalize_text(text).upper()
    text = text.translate(str.maketrans({"0": "O", "1": "I", "5": "S"}))
    text = "".join(
        char
        for char in unicodedata.normalize("NFD", text)
        if unicodedata.category(char) != "Mn"
    )
    text = re.sub(r"[^A-Z0-9:\-\/\n ]+", " ", text)
    text = re.sub(r"[ ]{2,}", " ", text)
    return text.strip()


def split_lines(text: str) -> list[tuple[str, str]]:
    """Devuelve lineas utiles como pares (raw_line, normalized_line)."""
    raw_text = normalize_text(text)
    normalized_text = normalize_for_matching(text)

    raw_lines = [line.strip() for line in raw_text.splitlines()]
    normalized_lines = [line.strip() for line in normalized_text.splitlines()]

    pairs = []
    for raw_line, normalized_line in zip(raw_lines, normalized_lines):
        if raw_line:
            pairs.append((raw_line, normalized_line))
    return pairs


def _line_contains_alias(normalized_line: str, aliases: list[str]) -> bool:
    normalized_aliases = [normalize_for_matching(alias) for alias in aliases]
    return any(alias in normalized_line for alias in normalized_aliases)


def _extract_inline_value(raw_line: str) -> str:
    for separator in [":", "-"]:
        if separator in raw_line:
            value = raw_line.split(separator, 1)[1].strip()
            if value:
                return value
    return ""


def _extract_value_after_alias(
    raw_line: str,
    normalized_line: str,
    aliases: list[str],
) -> str:
    inline_value = _extract_inline_value(raw_line)
    if inline_value:
        return inline_value

    raw_words = raw_line.split()
    for alias in sorted(aliases, key=len, reverse=True):
        alias_words = normalize_for_matching(alias).split()
        alias_prefix = " ".join(alias_words)
        if normalized_line.startswith(alias_prefix):
            if len(raw_words) > len(alias_words):
                return " ".join(raw_words[len(alias_words) :]).strip()
            return ""

    return ""


def _is_stop_line(normalized_line: str) -> bool:
    normalized_aliases = [normalize_for_matching(alias) for alias in STOP_ALIASES]
    return any(alias in normalized_line for alias in normalized_aliases)


def extract_field(lines: list[tuple[str, str]], aliases: list[str]) -> str | None:
    """Extrae un campo por etiqueta, buscando valor inline o en la linea siguiente."""
    for index, (raw_line, normalized_line) in enumerate(lines):
        if not _line_contains_alias(normalized_line, aliases):
            continue

        inline_value = _extract_value_after_alias(raw_line, normalized_line, aliases)
        if inline_value:
            return inline_value

        if index + 1 < len(lines):
            next_raw, next_normalized = lines[index + 1]
            if not _is_stop_line(next_normalized):
                return next_raw.strip() or None

    return None


def find_comment_start(lines: list[tuple[str, str]]) -> tuple[int, str] | tuple[None, None]:
    """Encuentra la linea donde comienza la seccion de comentarios."""
    for index, (raw_line, normalized_line) in enumerate(lines):
        if _line_contains_alias(normalized_line, COMMENT_ALIASES):
            return index, raw_line
    return None, None


def extract_comment(lines: list[tuple[str, str]]) -> str | None:
    """Extrae el comentario desde la ancla de observaciones hasta el final."""
    start_index, raw_anchor = find_comment_start(lines)
    if start_index is None:
        return None

    comment_parts = []
    anchor_normalized = lines[start_index][1]
    inline_value = _extract_value_after_alias(raw_anchor, anchor_normalized, COMMENT_ALIASES)
    if inline_value:
        comment_parts.append(inline_value)

    for raw_line, _ in lines[start_index + 1 :]:
        comment_parts.append(raw_line)

    comment = " ".join(part.strip() for part in comment_parts if part.strip())
    comment = re.sub(r"\s{2,}", " ", comment).strip()
    return comment or None


def parse_sections(text: str) -> dict:
    """Parsea texto OCR y devuelve metadatos mas comentario."""
    lines = split_lines(text)

    return {
        "nombre_evento": extract_field(lines, METADATA_ALIASES["nombre_evento"]),
        "fecha": extract_field(lines, METADATA_ALIASES["fecha"]),
        "relator": extract_field(lines, METADATA_ALIASES["relator"]),
        "comentario": extract_comment(lines),
    }
