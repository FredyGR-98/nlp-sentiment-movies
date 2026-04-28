"""Parser simple para transcribir la tabla de evaluacion."""

from __future__ import annotations

import re
from typing import Iterable

from src.parser.section_parser import COMMENT_ALIASES, METADATA_ALIASES, normalize_for_matching, normalize_text

TABLE_HEADER_HINTS = {"ITEM", "ITEMS", "ITEM 0 1 2 3 4 5", "0 1 2 3 4 5"}
MARK_RE = re.compile(r"[xX]")
SCORE_RANGE = range(6)


def _build_stop_aliases() -> set[str]:
    stop_aliases = set(COMMENT_ALIASES)
    for aliases in METADATA_ALIASES.values():
        stop_aliases.update(aliases)
    return stop_aliases


STOP_ALIASES = _build_stop_aliases()


def _normalize_label(text: str) -> str:
    normalized = normalize_for_matching(text)
    normalized = re.sub(r"\b[X]+\b", " ", normalized)
    normalized = re.sub(r"[^A-Z0-9 ]+", " ", normalized)
    normalized = re.sub(r"\s{2,}", " ", normalized)
    return normalized.strip()


def _looks_like_stop_line(normalized_line: str) -> bool:
    normalized_aliases = [normalize_for_matching(alias) for alias in STOP_ALIASES]
    return any(alias in normalized_line for alias in normalized_aliases)


def _looks_like_table_header(raw_line: str, normalized_line: str) -> bool:
    raw_upper = normalize_text(raw_line).upper()

    if raw_upper in TABLE_HEADER_HINTS or normalized_line in TABLE_HEADER_HINTS:
        return True

    digits = re.findall(r"\b[0-5]\b", raw_upper)
    return "ITEM" in raw_upper and len(digits) >= 4


def _clean_table_item(raw_line: str) -> str:
    item = re.sub(r"[\[\]\|_]+", " ", raw_line)
    item = re.sub(r"\b[xXfF]{1,3}\b\s*$", "", item)
    item = re.sub(r"\s{2,}", " ", item)
    return item.strip(" -:|")


def extract_table_lines(text: str) -> list[str]:
    """Obtiene las lineas de la seccion de tabla entre metadatos y comentarios."""
    lines = []
    inside_table = False
    saw_metadata = False

    for raw_line in normalize_text(text).splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue

        normalized_line = normalize_for_matching(raw_line)

        if _looks_like_stop_line(normalized_line):
            if any(
                normalize_for_matching(alias) in normalized_line
                for aliases in METADATA_ALIASES.values()
                for alias in aliases
            ):
                saw_metadata = True
            if inside_table:
                break
            continue

        if _looks_like_table_header(raw_line, normalized_line):
            inside_table = True
            continue

        if not inside_table and saw_metadata:
            if MARK_RE.search(raw_line) and re.search(r"[A-Za-z]", raw_line):
                inside_table = True

        if not inside_table:
            continue

        if re.fullmatch(r"[0-5 ]+", normalized_line):
            continue

        lines.append(raw_line)

    return lines


def parse_table_text(text: str) -> list[dict]:
    """Extrae las filas de la tabla desde texto OCR plano."""
    rows = []

    for raw_line in extract_table_lines(text):
        item = _clean_table_item(raw_line)
        if not item:
            continue

        rows.append(
            {
                "item": item,
                "marca_detectada": bool(MARK_RE.search(raw_line)),
                "texto_fila_original": raw_line,
                "puntaje": None,
            }
        )

    return rows


def _group_word_boxes_into_lines(word_boxes: list[dict], y_tolerance: int = 16) -> list[dict]:
    lines: list[dict] = []

    for box in sorted(word_boxes, key=lambda item: (item["top"], item["left"])):
        line = None
        for current in lines:
            if abs(current["top"] - box["top"]) <= y_tolerance:
                line = current
                break

        if line is None:
            line = {"top": box["top"], "tokens": []}
            lines.append(line)

        line["tokens"].append(box)
        line["top"] = min(line["top"], box["top"])

    for line in lines:
        line["tokens"].sort(key=lambda item: item["left"])
        line["text"] = " ".join(token["text"] for token in line["tokens"]).strip()
        line["normalized_text"] = normalize_for_matching(line["text"])
        line["left"] = min(token["left"] for token in line["tokens"])
        line["right"] = max(token["left"] + token["width"] for token in line["tokens"])
        line["bottom"] = max(token["top"] + token["height"] for token in line["tokens"])

    return lines


def _cluster_positions(values: Iterable[float], tolerance: int = 18) -> list[dict]:
    clusters: list[dict] = []

    for value in sorted(values):
        if not clusters or abs(value - clusters[-1]["center"]) > tolerance:
            clusters.append({"center": float(value), "count": 1})
            continue

        cluster = clusters[-1]
        cluster["center"] = (cluster["center"] * cluster["count"] + value) / (cluster["count"] + 1)
        cluster["count"] += 1

    return clusters


def _find_comment_top(word_lines: list[dict]) -> int | None:
    normalized_aliases = [normalize_for_matching(alias) for alias in COMMENT_ALIASES]
    for line in word_lines:
        if any(alias in line["normalized_text"] for alias in normalized_aliases):
            return line["top"]
    return None


def _candidate_table_lines(word_lines: list[dict], expected_rows: int) -> list[dict]:
    comment_top = _find_comment_top(word_lines)
    candidates = []

    for line in word_lines:
        if comment_top is not None and line["top"] >= comment_top:
            continue
        if line["left"] < 260:
            continue
        if _looks_like_stop_line(line["normalized_text"]):
            continue
        if _looks_like_table_header(line["text"], line["normalized_text"]):
            continue
        if not re.search(r"[A-Za-z]", line["text"]):
            continue
        candidates.append(line)

    if expected_rows and len(candidates) > expected_rows:
        candidates = candidates[-expected_rows:]

    return candidates


def _infer_column_centers(char_boxes: list[dict], table_top: int, table_bottom: int, min_x: int) -> list[float]:
    candidate_chars = []
    for box in char_boxes:
        if box["top"] < table_top - 15 or box["bottom"] > table_bottom + 15:
            continue
        if box["center_x"] <= min_x:
            continue
        if box["char"] not in {"|", "[", "]", "_", "1", "I", "l", "L", "D", "x", "X"}:
            continue
        candidate_chars.append(box["center_x"])

    clusters = _cluster_positions(candidate_chars, tolerance=20)
    clusters = [cluster for cluster in clusters if cluster["count"] >= 2]
    centers = [cluster["center"] for cluster in clusters]

    if len(centers) > 6:
        centers = centers[-6:]

    return centers


def _fallback_column_centers(mark_centers: list[float]) -> list[float]:
    if len(mark_centers) < 2:
        return []

    sorted_marks = sorted(mark_centers)
    gaps = [sorted_marks[index + 1] - sorted_marks[index] for index in range(len(sorted_marks) - 1)]
    positive_gaps = [gap for gap in gaps if gap > 8]
    if not positive_gaps:
        return []

    step = min(positive_gaps)
    max_center = max(sorted_marks)
    start = max_center - step * 5
    return [start + step * index for index in range(6)]


def enrich_table_with_positions(rows: list[dict], word_boxes: list[dict], char_boxes: list[dict]) -> list[dict]:
    """Intenta inferir el puntaje de cada fila usando posiciones OCR."""
    if not rows or not word_boxes:
        return rows

    word_lines = _group_word_boxes_into_lines(word_boxes)
    candidate_lines = _candidate_table_lines(word_lines, expected_rows=len(rows))
    if not candidate_lines:
        return rows

    for row, line in zip(rows, candidate_lines):
        row["texto_fila_ocr"] = line["text"]
        row["item_ocr"] = _clean_table_item(line["text"]) or row["item"]

        mark_tokens = []
        label_right = 0
        for token in line["tokens"]:
            token_text = token["text"].strip()
            if MARK_RE.search(token_text):
                mark_tokens.append(token)
            elif re.search(r"[A-Za-z]", token_text):
                label_right = max(label_right, token["left"] + token["width"])

        right_side_marks = [token for token in mark_tokens if token["left"] >= label_right]
        if right_side_marks:
            mark_token = max(right_side_marks, key=lambda token: token["left"])
            row["marca_detectada"] = True
            row["marca_texto"] = mark_token["text"]
            row["marca_x"] = mark_token["left"] + (mark_token["width"] / 2)

    table_top = min(line["top"] for line in candidate_lines)
    table_bottom = max(line["bottom"] for line in candidate_lines)
    min_x = min(line["right"] for line in candidate_lines)

    column_centers = _infer_column_centers(char_boxes, table_top, table_bottom, min_x)
    mark_centers = [row["marca_x"] for row in rows if row.get("marca_x") is not None]

    if len(column_centers) < 6:
        column_centers = _fallback_column_centers(mark_centers)

    if len(column_centers) == 6:
        for row in rows:
            mark_center = row.get("marca_x")
            if mark_center is None:
                continue
            nearest_index = min(
                range(len(column_centers)),
                key=lambda index: abs(mark_center - column_centers[index]),
            )
            row["puntaje"] = nearest_index

    for row in rows:
        row.pop("marca_x", None)

    return rows


def parse_evaluation_table(
    text: str,
    word_boxes: list[dict] | None = None,
    char_boxes: list[dict] | None = None,
) -> list[dict]:
    """Transcribe la tabla de evaluacion desde texto OCR y, si se puede, su puntaje."""
    rows = parse_table_text(text)
    if rows and word_boxes:
        rows = enrich_table_with_positions(rows, word_boxes, char_boxes or [])
    return rows


def build_table_matrix_rows(
    table_rows: list[dict],
    context: dict | None = None,
) -> list[dict]:
    """Convierte la tabla transcrita en filas estilo vector + matriz para Excel."""
    context = context or {}
    matrix_rows = []

    for index, row in enumerate(table_rows, 1):
        puntaje = row.get("puntaje")
        matrix_row = {
            **context,
            "vector_indice": index,
            "item": row.get("item"),
            "puntaje": puntaje,
            "marca_detectada": row.get("marca_detectada", False),
            "marca_texto": row.get("marca_texto"),
            "item_ocr": row.get("item_ocr") or row.get("item"),
            "texto_fila_ocr": row.get("texto_fila_ocr") or row.get("texto_fila_original"),
        }

        for score in SCORE_RANGE:
            matrix_row[f"marca_{score}"] = 1 if puntaje == score else 0

        matrix_rows.append(matrix_row)

    return matrix_rows


def build_table_visual_rows(table_rows: list[dict]) -> list[dict]:
    """Construye filas fieles al formulario para validacion visual en Excel."""
    visual_rows = []

    for index, row in enumerate(table_rows, start=2):
        puntaje = row.get("puntaje")
        visual_row = {"item": row.get("item")}

        for score in SCORE_RANGE:
            visual_row[str(score)] = 0

        if puntaje is not None and 0 <= puntaje <= 5:
            visual_row[str(puntaje)] = 1

        visual_row["puntaje_calculado"] = f"=SUMPRODUCT(B{index}:G{index},{{0,1,2,3,4,5}})"
        visual_rows.append(visual_row)

    return visual_rows
