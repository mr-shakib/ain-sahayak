"""
Parses cleaned page text into structured LawSection objects.

The pattern in Bangladesh legal PDFs (from lawjudiciary.gov.bd):
  - Chapter headings:  "CHAPTER I" / "CHAPTER XVI - OF OFFENCES..."
  - Section titles:    short line(s) before the section number  e.g. "Democracy\nand human rights"
  - Section body:      starts with "<number>." e.g. "11. The Republic shall..."

We build a state machine that reads line by line, tracking:
  current_chapter → current_title_lines → section_number + body
"""

import re
from pathlib import Path

from loguru import logger

from src.ingestion.pdf_extractor import extract_clean_text
from src.models.legal import LawSection, ProcessedLaw

# Matches section/article start: "1." "375." "27A." "2AA."
SECTION_START = re.compile(r"^(\d+[A-Z]{0,3}[a-z]?)\.\s+(.+)", re.DOTALL)

# Matches chapter headings
CHAPTER_HEADING = re.compile(
    r"^(CHAPTER\s+[IVXLCDM\d]+(?:\s*[-–]\s*.+)?|PART\s+[IVXLCDM\d]+(?:\s*[-–]\s*.+)?)",
    re.IGNORECASE,
)

# Lines that look like section title text (short, no period at start)
# Titles are typically 1-6 words, Title Case or ALL CAPS
LIKELY_TITLE = re.compile(r"^[A-Z][A-Za-z\s,'\-]{2,60}$")


def _is_continuation(line: str) -> bool:
    """True if line continues the previous section body (not a new section or title)."""
    if SECTION_START.match(line):
        return False
    if CHAPTER_HEADING.match(line):
        return False
    return True


def parse_law(
    pdf_path: Path,
    law_id: str,
    law_name: str,
) -> ProcessedLaw:
    """
    Parse a legal PDF into a list of structured sections.
    """
    pages = extract_clean_text(pdf_path)

    sections: list[LawSection] = []
    current_chapter = "Preamble"
    pending_title_lines: list[str] = []
    current_section_num: str | None = None
    current_section_body: list[str] = []
    current_page = 1

    def flush_section() -> None:
        """Save the in-progress section to sections list."""
        if current_section_num and current_section_body:
            title = " ".join(pending_title_lines).strip() or current_section_num
            content = " ".join(current_section_body).strip()
            if len(content) > 30:  # skip near-empty sections
                sections.append(
                    LawSection(
                        law_id=law_id,
                        law_name=law_name,
                        section_number=current_section_num,
                        title=title,
                        chapter=current_chapter,
                        content=content,
                        page_number=current_page,
                    )
                )

    for page_num, text in pages:
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue

            # Detect chapter headings
            if CHAPTER_HEADING.match(line):
                current_chapter = line
                pending_title_lines = []
                continue

            # Detect section start
            section_match = SECTION_START.match(line)
            if section_match:
                flush_section()
                current_section_num = section_match.group(1)
                current_section_body = [section_match.group(2)]
                current_page = page_num
                # Title was whatever was pending before this line
                # (don't clear yet — flush_section reads it)
                continue

            # If we're inside a section, accumulate body text
            if current_section_num:
                current_section_body.append(line)
                pending_title_lines = []  # reset title buffer once body starts
            else:
                # We're between sections — this might be a title for the next one
                if LIKELY_TITLE.match(line):
                    pending_title_lines.append(line)

    # Don't forget the last section
    flush_section()

    logger.info(f"Parsed {len(sections)} sections from {pdf_path.name}")
    return ProcessedLaw(
        law_id=law_id,
        law_name=law_name,
        source_file=pdf_path.name,
        total_sections=len(sections),
        sections=sections,
    )
