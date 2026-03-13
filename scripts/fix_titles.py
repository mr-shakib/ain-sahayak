"""
Script: fix_titles.py

Many sections — especially from the Labour Act gazette format — have titles
embedded at the start of their content text, like:

  "Payment of wages for unavailed leave.If the service of a worker..."

But our Phase 2 parser stored the title as just the section number.

This script:
1. Reads all sections.json files
2. For sections where title == section_number, extracts title from content
3. Rewrites sections.json and chunks.json with corrected titles
4. Does NOT require re-reading PDFs

Pattern: title = text before the first "." that's followed by whitespace or "("
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.chunker import chunk_law
from src.models.legal import LawSection, ProcessedLaw

PROCESSED_DIR = Path(__file__).parent.parent / "data" / "processed"

# Matches "Some Title Text.(1) Body..." or "Some Title Text.Body..."
# Group 1 = title, captured before the period + (space or "(")
TITLE_PATTERN = re.compile(r"^([A-Z][^.]{3,80}?)\.([\s\(\[]|$)")


def extract_title_from_content(content: str) -> str | None:
    match = TITLE_PATTERN.match(content)
    if match:
        candidate = match.group(1).strip()
        # Sanity check: titles shouldn't be too long or look like body text
        if 3 <= len(candidate.split()) <= 12:
            return candidate
    return None


def fix_law(law_dir: Path) -> int:
    sections_file = law_dir / "sections.json"
    if not sections_file.exists():
        return 0

    raw = json.loads(sections_file.read_text(encoding="utf-8"))
    fixed_count = 0

    for s in raw:
        # Only fix sections where title is just the section number
        if s["title"] == s["section_number"]:
            extracted = extract_title_from_content(s["content"])
            if extracted:
                s["title"] = extracted
                fixed_count += 1

    # Save fixed sections
    sections_file.write_text(
        json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    # Regenerate chunks with fixed titles
    sections = [LawSection(**s) for s in raw]
    law_id = law_dir.name
    law_name = raw[0]["law_name"] if raw else law_id

    processed = ProcessedLaw(
        law_id=law_id,
        law_name=law_name,
        source_file=f"{law_id}.pdf",
        total_sections=len(sections),
        sections=sections,
    )
    chunks = chunk_law(processed)

    chunks_file = law_dir / "chunks.json"
    chunks_file.write_text(
        json.dumps([c.model_dump() for c in chunks], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # Update summary
    summary_file = law_dir / "summary.json"
    if summary_file.exists():
        summary = json.loads(summary_file.read_text())
        summary["total_chunks"] = len(chunks)
        summary_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return fixed_count


def main() -> None:
    total_fixed = 0
    for law_dir in sorted(PROCESSED_DIR.iterdir()):
        if law_dir.is_dir():
            fixed = fix_law(law_dir)
            print(f"{law_dir.name}: {fixed} titles fixed")
            total_fixed += fixed
    print(f"\nTotal titles fixed: {total_fixed}")
    print("Now re-run: poetry run python scripts/upload_to_qdrant.py --recreate")


if __name__ == "__main__":
    main()
