"""
resume_parser.py
----------------
Developer: Eman Rehman

Extracts readable text from an uploaded resume file.
Supported formats: .txt, .pdf, .docx

Extra libraries (listed in requirements.txt):
    pypdf        -> reads text from PDF files
    python-docx  -> reads text from Word (.docx) files
"""

import io

SUPPORTED_TYPES = ["txt", "pdf", "docx"]
MAX_FILE_SIZE_MB = 5


def read_txt(file_bytes):
    """Read a plain text file. Tries UTF-8 first, then Latin-1."""
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1")


def read_pdf(file_bytes):
    """Read all pages of a PDF and join their text."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(file_bytes))
    pages_text = []
    for page in reader.pages:
        pages_text.append(page.extract_text() or "")
    return "\n".join(pages_text)


def read_docx(file_bytes):
    """Read all paragraphs (and table cells) of a Word document."""
    from docx import Document

    document = Document(io.BytesIO(file_bytes))
    lines = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                lines.append(cell.text)
    return "\n".join(lines)


def extract_text_from_file(file_name, file_bytes):
    """
    Extract text from an uploaded file.
    Returns a tuple: (text, error_message)
        - On success: (text, None)
        - On failure: ("", "explanation for the user")
    """
    if not file_name or file_bytes is None:
        return "", "No file was uploaded."

    extension = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
    if extension not in SUPPORTED_TYPES:
        return "", "Unsupported file type. Please upload a .txt, .pdf or .docx file."

    if len(file_bytes) == 0:
        return "", "The uploaded file is empty."

    if len(file_bytes) > MAX_FILE_SIZE_MB * 1024 * 1024:
        return "", f"The file is larger than {MAX_FILE_SIZE_MB} MB. Please upload a smaller file."

    try:
        if extension == "txt":
            text = read_txt(file_bytes)
        elif extension == "pdf":
            text = read_pdf(file_bytes)
        else:
            text = read_docx(file_bytes)
    except Exception:
        # Corrupted or password-protected files end up here
        return "", (
            "This file could not be read. It may be corrupted or protected. "
            "Try another file or paste your resume text instead."
        )

    if not text or not text.strip():
        return "", (
            "No readable text was found in this file. If it is a scanned PDF (an image), "
            "please paste your resume text instead."
        )

    return text.strip(), None
