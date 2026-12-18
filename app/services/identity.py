from __future__ import annotations
import re

PAIR_PATTERN = re.compile(r"^(\d{6})(A)?$", re.IGNORECASE)
DOTTED_CODE_PATTERN = re.compile(r"^\d{2}\.\d{3}\.(?:\d[A-Z]?|\d/[A-Z]|[A-Z])$", re.IGNORECASE)
COMPACT_CODE_PATTERN = re.compile(r"^(?:\d{6}(?:[A-Z]|/[A-Z])?|\d{5}[A-Z])$", re.IGNORECASE)

def normalize_code(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip().upper()
    if not any(char.isalnum() for char in text):
        return None
    if text.endswith(".0") and text[:-2].isdigit():
        text = text[:-2]
    # Keep suffixes distinct while accepting their dotted search forms:
    # DBFTP includes A/B/C, slash-A, and a five-digit code with a letter suffix.
    compact = text.replace(".", "")
    if COMPACT_CODE_PATTERN.fullmatch(compact) and DOTTED_CODE_PATTERN.fullmatch(text):
        text = compact
    return text or None

def is_product_code(code: str | None) -> bool:
    normalized = normalize_code(code) or ""
    return bool(re.fullmatch(r"37\d{4}A?", normalized))

def is_cut_code(code: str | None) -> bool:
    normalized = normalize_code(code) or ""
    return bool(re.fullmatch(r"47\d{4}A?", normalized))

def pair_code_for(code: str) -> str | None:
    """Return the confirmed normal/A counterpart only for six-digit codes.

    Literal forms such as 123456/A are intentionally not paired.
    """
    normalized = normalize_code(code)
    if not normalized:
        return None
    match = PAIR_PATTERN.fullmatch(normalized)
    if not match:
        return None
    base, suffix = match.groups()
    return base if suffix else base + "A"

def code_side(code: str) -> str:
    normalized = normalize_code(code) or ""
    match = PAIR_PATTERN.fullmatch(normalized)
    if not match:
        return "indefinido"
    return "verso" if match.group(2) else "frente"
