"""Document parsers — convert various formats to plain text."""

from pathlib import Path

from PyPDF2 import PdfReader
from bs4 import BeautifulSoup


def parse_pdf(file_path: str | Path) -> str:
    """Extract text from a PDF file."""
    reader = PdfReader(file_path)
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages)


def parse_html(content: str) -> str:
    """Extract text from HTML content, stripping tags."""
    soup = BeautifulSoup(content, "html.parser")
    # Remove script and style elements
    for element in soup(["script", "style", "nav", "footer", "header"]):
        element.decompose()
    text = soup.get_text(separator="\n", strip=True)
    # Collapse multiple blank lines
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)


def parse_text(content: str) -> str:
    """Pass through plain text with basic cleanup."""
    return content.strip()


def parse_document(content: str, content_type: str = "text") -> str:
    """Parse a document based on its content type.

    Args:
        content: Raw document content (text or HTML)
        content_type: One of 'text', 'html', 'markdown'
    """
    parsers = {
        "text": parse_text,
        "html": parse_html,
        "markdown": parse_text,  # markdown is already readable
    }
    parser = parsers.get(content_type, parse_text)
    return parser(content)
