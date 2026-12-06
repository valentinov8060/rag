import os
import re
import sys

import pdfplumber


def normalize_text(text: str) -> str:
    """Join hyphenated line breaks, normalize whitespace, and clean up blank lines."""
    if not text:
        return ""

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", text)

    lines = text.split("\n")
    normalized_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            normalized_lines.append("")
        else:
            normalized_lines.append(re.sub(r"[ \t]+", " ", stripped))

    result_lines = []
    blank_count = 0
    for line in normalized_lines:
        if line == "":
            blank_count += 1
            if blank_count <= 1:
                result_lines.append("")
        else:
            blank_count = 0
            result_lines.append(line)

    while result_lines and result_lines[0] == "":
        result_lines.pop(0)
    while result_lines and result_lines[-1] == "":
        result_lines.pop()

    return "\n".join(result_lines)


def extract_pdf_text(pdf_path: str) -> str:
    """Extract normalized text per page with page markers from a PDF file."""
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    pages_text = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for i, page in enumerate(pdf.pages):
                page_num = i + 1
                try:
                    raw_text = page.extract_text() or ""
                    if len(raw_text.strip()) < 20:
                        print(
                            f"Warning: Page {page_num} has little or no extracted text "
                            "(possible scanned image).",
                            file=sys.stderr,
                        )
                    pages_text.append(f"[HALAMAN {page_num}]\n{raw_text}")
                except Exception as e:
                    print(
                        f"Warning: Could not extract text from page {page_num}: {e}",
                        file=sys.stderr,
                    )
                    pages_text.append(f"[HALAMAN {page_num}]")
    except Exception as e:
        raise RuntimeError(f"Failed to process PDF file {pdf_path}: {e}")

    return normalize_text("\n\n".join(pages_text))
