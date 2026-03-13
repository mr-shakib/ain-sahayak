"""
Extracts raw text from legal PDFs page by page.

Why pdfplumber over PyMuPDF here?
pdfplumber is better at preserving line-by-line layout for structured text,
which is critical for detecting section boundaries in legal documents.
PyMuPDF is faster but collapses layout in ways that break our parser.
"""

import re
from pathlib import Path

import pdfplumber
from loguru import logger


def extract_pages(pdf_path: Path) -> list[tuple[int, str]]:
    """
    Extract text from each page of a PDF.
    Returns list of (page_number, text) tuples.
    Page numbers are 1-indexed.
    """
    results: list[tuple[int, str]] = []

    with pdfplumber.open(pdf_path) as pdf:
        logger.info(f"Extracting {len(pdf.pages)} pages from {pdf_path.name}")
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text()
            if text:
                results.append((i, text))

    logger.info(f"Extracted text from {len(results)} pages")
    return results


def clean_page_text(text: str, law_name_hint: str = "") -> str:
    """
    Remove noise that appears on every page but carries no legal content:
    - Date headers (e.g. "12/03/2026 The Penal Code, 1860")
    - Page numbers standing alone
    - Repeated law name headers
    """
    lines = text.splitlines()
    cleaned: list[str] = []

    for line in lines:
        stripped = line.strip()

        # Skip empty lines (we'll re-add paragraph breaks later)
        if not stripped:
            continue

        # Skip date-prefixed headers: "12/03/2026 The Penal Code, 1860"
        if re.match(r"^\d{2}/\d{2}/\d{4}\s+", stripped):
            continue

        # Skip standalone page numbers
        if re.match(r"^\d{1,4}$", stripped):
            continue

        cleaned.append(stripped)

    return "\n".join(cleaned)


def extract_clean_text(pdf_path: Path) -> list[tuple[int, str]]:
    """Full pipeline: extract + clean. Returns (page_num, clean_text) pairs."""
    raw_pages = extract_pages(pdf_path)
    law_name = pdf_path.stem.replace("_", " ").title()
    return [
        (page_num, clean_page_text(text, law_name))
        for page_num, text in raw_pages
    ]
