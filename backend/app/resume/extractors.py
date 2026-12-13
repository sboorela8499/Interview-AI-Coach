"""Turn an uploaded file into plain text. To support a format, add an extractor."""

import io
import zipfile
from typing import Protocol

from docx import Document
from pypdf import PdfReader

from app.core.errors import AppError

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_TEXT_CHARS = 12_000
MIN_TEXT_CHARS = 200
MAX_PDF_PAGES = 5
MAX_DOCX_UNZIPPED_BYTES = 20 * 1024 * 1024


class TextExtractor(Protocol):
    extensions: tuple[str, ...]

    def extract(self, data: bytes) -> str: ...


def _unreadable(message: str) -> AppError:
    return AppError(422, "resume_unreadable", message)


class PdfExtractor:
    extensions = (".pdf",)

    def extract(self, data: bytes) -> str:
        reader = PdfReader(io.BytesIO(data))
        if len(reader.pages) > MAX_PDF_PAGES:
            raise _unreadable(f"Upload a resume of at most {MAX_PDF_PAGES} pages.")
        return "\n".join(page.extract_text() or "" for page in reader.pages)


class DocxExtractor:
    extensions = (".docx",)

    def extract(self, data: bytes) -> str:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(i.file_size for i in archive.infolist()) > MAX_DOCX_UNZIPPED_BYTES:
                raise _unreadable("That document is too large to process.")
        doc = Document(io.BytesIO(data))
        lines = [p.text for p in doc.paragraphs]
        for table in doc.tables:  # many resume templates lay content out in tables
            for row in table.rows:
                lines.append(" | ".join(dict.fromkeys(cell.text for cell in row.cells)))
        return "\n".join(lines)


class PlainTextExtractor:
    extensions = (".txt",)

    def extract(self, data: bytes) -> str:
        return data.decode("utf-8", errors="replace")


class ResumeTextReader:
    def __init__(self, extractors: list[TextExtractor]):
        self._by_extension = {ext: e for e in extractors for ext in e.extensions}

    def read(self, filename: str, data: bytes) -> str:
        extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        extractor = self._by_extension.get(extension)
        if extractor is None:
            raise AppError(415, "unsupported_file", "Upload a PDF, DOCX or TXT file.")
        if len(data) > MAX_FILE_BYTES:
            raise AppError(413, "file_too_large", "The file must be 2 MB or smaller.")
        try:
            text = extractor.extract(data).strip()
        except AppError:
            raise
        except Exception:  # parsers raise many types on damaged or encrypted files
            raise _unreadable("We couldn't read that file. It may be damaged or password protected.")
        if len(text) < MIN_TEXT_CHARS:
            raise _unreadable(
                "We found very little text. If your resume is a scanned image, an ATS can't "
                "read it either: export it as a text-based PDF or DOCX."
            )
        if len(text) > MAX_TEXT_CHARS:
            raise _unreadable("Your resume is too long. Keep it to a few pages.")
        return text


def default_reader() -> ResumeTextReader:
    return ResumeTextReader([PdfExtractor(), DocxExtractor(), PlainTextExtractor()])
