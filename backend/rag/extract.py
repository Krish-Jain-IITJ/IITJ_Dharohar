"""Turns an email (already approved by filters.py) into clean text. Pure functions."""
import io
import os
import re
from html.parser import HTMLParser

MAX_ATTACH_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 30
MAX_CHARS_PER_PART = 20000


class _HTMLText(HTMLParser):
    SKIP = {"script", "style", "head", "title"}
    BREAK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip += 1
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        elif tag in self.BREAK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(html):
    parser = _HTMLText()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts)


QUOTE_START = re.compile(r"^(on .{5,200} wrote:|-{2,}\s*original message\s*-{2,})", re.I)
FOOTER = re.compile(
    r"(unsubscribe|you are receiving this (e-?mail|message) because|to stop receiving)", re.I
)


def clean_body(text):
    """Drop quoted replies, the signature and the newsletter footer."""
    keep = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.rstrip()
        stripped = line.strip()
        if stripped == "--" or QUOTE_START.match(stripped) or FOOTER.search(stripped):
            break
        if stripped.startswith(">"):
            continue
        keep.append(line)
    out = "\n".join(keep)
    out = re.sub(r"[ \t]+", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip()


def body_text(msg):
    """msg must be parsed with email.policy.default."""
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is None:
        return ""
    try:
        content = part.get_content()
    except Exception:
        return ""
    if part.get_content_type() == "text/html":
        content = html_to_text(content)
    return clean_body(content)[:MAX_CHARS_PER_PART]


def _pdf_text(data):
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            return ""
        return "\n".join((p.extract_text() or "") for p in reader.pages[:MAX_PDF_PAGES])
    except Exception:
        return ""


def _docx_text(data):
    try:
        from docx import Document
        doc = Document(io.BytesIO(data))
        lines = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(lines)
    except Exception:
        return ""


def _ics_text(raw):
    text = raw.replace("\r\n ", "").replace("\n ", "")         # unfold long lines
    wanted = []
    for key in ("SUMMARY", "DTSTART", "DTEND", "LOCATION", "DESCRIPTION"):
        m = re.search(rf"^{key}[^:\n]*:(.+)$", text, re.M)
        if m:
            wanted.append(f"{key.title()}: {m.group(1).strip()}")
    return "Calendar invite - " + "; ".join(wanted) if wanted else ""


def attachments(msg):
    """[{name, text, note}] for every real attachment. Never executes anything."""
    out = []
    for part in msg.iter_attachments():
        if part.get("Content-ID") and part.get_content_maintype() == "image":
            continue                                   # logo pasted into a signature
        name = os.path.basename((part.get_filename() or "attachment").replace("\\", "/"))[:200]
        ext = os.path.splitext(name)[1].lower()
        try:
            data = part.get_payload(decode=True) or b""
        except Exception:
            data = b""

        item = {"name": name, "text": "", "note": ""}
        if len(data) > MAX_ATTACH_BYTES:
            item["note"] = "too large to read"
        elif ext == ".pdf":
            item["text"] = _pdf_text(data)
        elif ext == ".docx":
            item["text"] = _docx_text(data)
        elif ext in (".txt", ".csv", ".md"):
            item["text"] = data.decode("utf-8", errors="replace")
        elif ext == ".ics":
            item["text"] = _ics_text(data.decode("utf-8", errors="replace"))
        else:
            item["note"] = "not read"
        item["text"] = item["text"][:MAX_CHARS_PER_PART].strip()
        out.append(item)
    return out
