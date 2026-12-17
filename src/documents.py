import csv
import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from docx import Document as WordDocument

from .config import MAX_FILE
from .schemas import Citation, Investigation


@dataclass(frozen=True)
class Document:
    id: str
    name: str
    version: int
    digest: str
    content: bytes
    sections: dict[str, str]


def extract(name, data):
    if not 0 < len(data) <= MAX_FILE:
        raise ValueError("File must be between one byte and 5 MB.")
    suffix = Path(name).suffix.lower()
    try:
        if suffix == ".pdf" and data.startswith(b"%PDF-"):
            import pymupdf
            with pymupdf.open(stream=data, filetype="pdf") as pdf:
                if pdf.needs_pass or len(pdf) > 150 or pdf.embfile_count():
                    raise ValueError("Encrypted PDFs, attachments and files over 150 pages are unsupported.")
                parts = {f"Page {i}": p.get_text().strip() for i, p in enumerate(pdf, 1)}
        elif suffix == ".docx" and data.startswith(b"PK"):
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                entries = archive.infolist()
                if len(entries) > 300 or sum(e.file_size for e in entries) > 20 * MAX_FILE:
                    raise ValueError("Expanded Word document exceeds the extraction limit.")
                names = {e.filename.casefold() for e in entries}
                if ("word/document.xml" not in names or any(
                    "vbaproject" in n or n.startswith(("word/embeddings/", "word/activex/")) for n in names
                )):
                    raise ValueError("Unsupported Word package.")
            word = WordDocument(io.BytesIO(data))
            parts = {f"Paragraph {i}": p.text for i, p in enumerate(word.paragraphs, 1)}
            parts.update({
                f"Table {i}, row {j}": " | ".join(c.text for c in row.cells)
                for i, table in enumerate(word.tables, 1) for j, row in enumerate(table.rows, 1)
            })
        elif suffix in (".txt", ".csv"):
            content = data.decode("utf-8-sig")
            if any(ord(char) < 32 and char not in "\r\n\t" for char in content):
                raise ValueError("Invalid text file.")
            if suffix == ".csv":
                reader = csv.reader(io.StringIO(content, newline=""), strict=True)
                parts = {f"Row {i}": " | ".join(row) for i, row in enumerate(reader, 1)}
            else:
                parts = {f"Line {i}": line for i, line in enumerate(content.splitlines(), 1)}
        else:
            raise ValueError("Unsupported file format or invalid signature.")
    except Exception as error:
        if type(error) is ValueError:
            raise
        raise ValueError("File could not be safely extracted.") from None
    parts = {k: v for k, v in parts.items() if v.strip()}
    if not parts or len(parts) > 2500 or sum(map(len, parts.values())) > 350000:
        raise ValueError("Document must contain extractable text within the extraction limit.")
    return parts


def make_document(identifier, name, version, data):
    name = re.split(r"[/\\]", name)[-1]
    if not 1 <= len(name) <= 180 or any(ord(c) < 32 for c in name):
        raise ValueError("Invalid filename.")
    return Document(identifier, name, version, hashlib.sha256(data).hexdigest(), data, extract(name, data))


def normalized(text):
    return " ".join(text.split())


def validate_citation(citation: Citation, docs):
    section = docs.get((citation.document, citation.version), {}).get(citation.location)
    quote = normalized(citation.quote)
    return bool(section and len(quote) >= 12 and quote in normalized(section))


def citations(result):
    for item in [*result.findings, *result.relationships, *result.challenges, *result.readiness]:
        for field in ("evidence", "supporting", "counterevidence"):
            yield from getattr(item, field, [])


def verify(result: Investigation, docs):
    if any(not validate_citation(cite, docs) for cite in citations(result)):
        raise ValueError("Investigation included an unverified evidence reference.")
    for item in result.findings:
        if item.evidence_status in ("Documented", "Disputed") and not item.evidence:
            raise ValueError("A documented or disputed finding needs supporting evidence.")
    for edge in result.relationships:
        if edge.status == "Documented" and not edge.evidence:
            raise ValueError("A documented relationship needs supporting evidence.")
    keys = [item.key for item in result.findings]
    if len(keys) != len(set(keys)) or set(keys) & set(result.resolved_keys):
        raise ValueError("Investigation finding identifiers overlap.")
    return result

