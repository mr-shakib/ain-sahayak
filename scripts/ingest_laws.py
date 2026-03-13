"""
Script: ingest_laws.py

Orchestrates the full ingestion pipeline for all Phase 1 laws:
  PDF → extract → parse → chunk → save as JSON

Run with:
  poetry run python scripts/ingest_laws.py

Output goes to data/processed/<law_id>/
"""

import json
import sys
from pathlib import Path

from loguru import logger

# Make src importable when running as a script
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.chunker import chunk_law
from src.ingestion.legal_parser import parse_law

# Maps PDF filename → (law_id, human-readable law name)
LAWS = {
    "penal_code.pdf": ("penal_code_1860", "The Penal Code, 1860"),
    "constitution_bangladesh.pdf": ("constitution_bangladesh", "The Constitution of Bangladesh"),
    "code_of_criminal_act.pdf": ("crpc_1898", "Code of Criminal Procedure, 1898"),
    "cyber_security.pdf": ("cyber_security_act_2018", "Cyber Security Act, 2018"),
    "bangladesh_labour_act.pdf": ("labour_act_2006", "Bangladesh Labour Act, 2006"),
    "the_civil_courts_act.pdf": ("civil_courts_act_1887", "The Civil Courts Act, 1887"),
}

DATA_DIR = Path(__file__).parent.parent / "data"
RAW_DIR = DATA_DIR.parent  # PDFs are in the project root
PROCESSED_DIR = DATA_DIR / "processed"


def ingest_one(pdf_filename: str, law_id: str, law_name: str) -> None:
    pdf_path = RAW_DIR / pdf_filename

    if not pdf_path.exists():
        logger.warning(f"PDF not found: {pdf_path}, skipping.")
        return

    logger.info(f"Processing: {law_name}")

    # Step 1: Parse PDF into sections
    law = parse_law(pdf_path, law_id, law_name)
    logger.info(f"  → {law.total_sections} sections extracted")

    # Step 2: Chunk sections
    chunks = chunk_law(law)
    logger.info(f"  → {len(chunks)} chunks created")

    # Step 3: Save to JSON
    output_dir = PROCESSED_DIR / law_id
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save sections
    sections_file = output_dir / "sections.json"
    sections_file.write_text(
        json.dumps(
            [s.model_dump() for s in law.sections],
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Save chunks
    chunks_file = output_dir / "chunks.json"
    chunks_file.write_text(
        json.dumps(
            [c.model_dump() for c in chunks],
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Save summary
    summary = {
        "law_id": law_id,
        "law_name": law_name,
        "source_file": pdf_filename,
        "total_sections": law.total_sections,
        "total_chunks": len(chunks),
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    logger.success(f"  ✓ Saved to {output_dir}")


def main() -> None:
    logger.info("Starting Ain Sahayak ingestion pipeline")
    logger.info(f"Processing {len(LAWS)} laws...\n")

    total_sections = 0
    total_chunks = 0

    for pdf_filename, (law_id, law_name) in LAWS.items():
        ingest_one(pdf_filename, law_id, law_name)

        summary_file = PROCESSED_DIR / law_id / "summary.json"
        if summary_file.exists():
            s = json.loads(summary_file.read_text())
            total_sections += s["total_sections"]
            total_chunks += s["total_chunks"]

    logger.info("\n" + "=" * 50)
    logger.info(f"Pipeline complete.")
    logger.info(f"Total sections: {total_sections}")
    logger.info(f"Total chunks:   {total_chunks}")
    logger.info("=" * 50)


if __name__ == "__main__":
    main()
