from pydantic import BaseModel, Field


class LawSection(BaseModel):
    """A single section/article extracted from a legal document."""

    law_id: str  # e.g. "penal_code_1860"
    law_name: str  # e.g. "The Penal Code, 1860"
    section_number: str  # e.g. "375"
    title: str  # e.g. "Rape"
    chapter: str  # e.g. "Chapter XVI"
    content: str  # full text of the section
    page_number: int


class LawChunk(BaseModel):
    """A chunk derived from a LawSection, ready for embedding."""

    chunk_id: str  # "{law_id}_s{section_number}_c{chunk_index}"
    law_id: str
    law_name: str
    section_number: str
    title: str
    chapter: str
    text: str  # the actual text to embed
    chunk_index: int
    total_chunks: int
    page_number: int


class ProcessedLaw(BaseModel):
    """All sections extracted from one legal document."""

    law_id: str
    law_name: str
    source_file: str
    total_sections: int
    sections: list[LawSection] = Field(default_factory=list)
