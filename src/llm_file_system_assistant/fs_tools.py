"""File system tools for reading, listing, writing and searching resume files."""

from datetime import datetime
from pathlib import Path

import pymupdf  # PDF reading
from docx import Document  # DOCX reading


def _extract_text(path: Path) -> str:
    """Return the plain text of a PDF, DOCX or TXT file."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        with pymupdf.open(path) as pdf:
            return "\n".join(page.get_text() for page in pdf)
    if ext == ".docx":
        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                paragraphs.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(paragraphs)
    if ext == ".txt":
        return path.read_text(encoding="utf-8")
    raise ValueError(f"Unsupported file type: {ext} (use .pdf, .docx or .txt)")


def read_file(filepath: str) -> dict:
    """Read a resume file and return its text content and metadata."""
    path = Path(filepath)
    if not path.is_file():
        return {"success": False, "error": f"File not found: {filepath}"}
    try:
        content = _extract_text(path)
    except Exception as e:
        return {"success": False, "error": f"Could not read {filepath}: {e}"}

    return {
        "success": True,
        "content": content,
        "metadata": {
            "name": path.name,
            "type": path.suffix.lower(),
            "size_bytes": path.stat().st_size,
            "modified": datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "word_count": len(content.split()),
        },
    }


def list_files(directory: str, extension: str = None) -> list:
    """List files in a directory, optionally filtered by extension (e.g. '.pdf')."""
    folder = Path(directory)
    if not folder.is_dir():
        raise FileNotFoundError(f"Directory not found: {directory}")

    if extension and not extension.startswith("."):
        extension = "." + extension

    files = []
    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue
        if extension and path.suffix.lower() != extension.lower():
            continue
        stat = path.stat()
        files.append({
            "name": path.name,
            "path": str(path),
            "size_bytes": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
        })
    return files


def write_file(filepath: str, content: str) -> dict:
    """Write text to a file, creating parent directories if needed."""
    try:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return {"success": True, "filepath": str(path), "bytes_written": len(content.encode("utf-8"))}
    except Exception as e:
        return {"success": False, "error": f"Could not write {filepath}: {e}"}


def search_in_file(filepath: str, keyword: str) -> dict:
    """Case-insensitive keyword search. Each match includes the lines around it."""
    if not keyword.strip():
        return {"success": False, "error": "Keyword cannot be empty."}

    result = read_file(filepath)
    if not result["success"]:
        return result

    lines = result["content"].splitlines()
    matches = []
    for i, line in enumerate(lines):
        if keyword.lower() in line.lower():
            # Context = the line before, the matching line, and the line after.
            context = " ".join(lines[max(0, i - 1): i + 2]).strip()
            matches.append({"line_number": i + 1, "line": line.strip(), "context": context})

    return {"success": True, "keyword": keyword, "match_count": len(matches), "matches": matches}
