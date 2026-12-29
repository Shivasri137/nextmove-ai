"""Parse text from a user's own PDF or DOCX. Raw uploads are not retained."""
import io
import re
import zipfile
from pypdf import PdfReader
from docx import Document
MAX_BYTES=5*1024*1024
def extract(filename,data):
    if not data or len(data)>MAX_BYTES: raise ValueError("Upload a nonempty PDF or DOCX under 5 MB.")
    name=filename.lower()
    try:
        if name.endswith(".pdf") and data.startswith(b"%PDF"):
            reader=PdfReader(io.BytesIO(data))
            if reader.is_encrypted: raise ValueError("Encrypted PDFs are not supported.")
            if len(reader.pages)>20: raise ValueError("Use a resume of no more than 20 pages.")
            text="\n".join(p.extract_text() or "" for p in reader.pages)
        elif name.endswith(".docx") and data.startswith(b"PK"):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sum(i.file_size for i in z.infolist())>25*1024*1024: raise ValueError("Document is too large after decompression.")
            document=Document(io.BytesIO(data))
            text="\n".join([p.text for p in document.paragraphs]+[cell.text for t in document.tables for row in t.rows for cell in row.cells])
        else: raise ValueError("Select a valid PDF or Word (.docx) file.")
    except ValueError: raise
    except Exception: raise ValueError("Could not read this resume. Export a text-based PDF or DOCX.")
    text="\n".join(re.sub(r"[^\S\n]+"," ",l).strip() for l in text.splitlines() if l.strip()).strip()
    if len(text)<35: raise ValueError("No readable resume text. Scanned PDFs need OCR; upload a text-based PDF or DOCX.")
    # Basic contact redaction; other personal identifiers may remain.
    text=re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}","[email removed]",text)
    text=re.sub(r"(?<!\w)(?:\+?\d[\d ().-]{8,}\d)(?!\w)","[number removed]",text)
    text=re.sub(r"https?://\S+","[link removed]",text)
    return text[:16000]
