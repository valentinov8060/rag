#!/usr/bin/env python3
"""
PDF Text Ingestion and Normalization Script for RAG.

Accepts a PDF file, extracts text page by page using pdfplumber,
adds page markers, joins hyphenated line breaks, normalizes whitespace,
and writes the result to a text file.
"""

import argparse
import os
import re
import sys

import pdfplumber


def main():
    parser = argparse.ArgumentParser(
        description="Extract and normalize text from a PDF file for RAG."
    )
    parser.add_argument("pdf_path", help="Path to the input PDF file")
    parser.add_argument(
        "-o",
        "--output",
        help="Path to the output text file (default: <pdf_filename>.txt)",
    )

    args = parser.parse_args()

    pdf_path = args.pdf_path
    if args.output:
        output_path = args.output
    else:
        base, _ = os.path.splitext(pdf_path)
        output_path = f"{base}.txt"

    try:
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        print(f"Extracting text from {pdf_path}...")

        pages_text = []
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for i, page in enumerate(pdf.pages):
                    page_num = i + 1
                    try:
                        raw_text = page.extract_text() or ""
                        if len(raw_text.strip()) < 20:
                            print(
                                f"Warning: Page {page_num} has little or no extracted text (possible scanned image).",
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

        combined_text = "\n\n".join(pages_text)

        if not combined_text:
            normalized_text = ""
        else:
            # Normalize line endings
            text = combined_text.replace("\r\n", "\n").replace("\r", "\n")

            # Join words broken across lines with a hyphen (e.g., "penghasil-\nan" -> "penghasilan")
            text = re.sub(r"(\w+)-\s*\n\s*(\w+)", r"\1\2", text)

            lines = text.split("\n")
            normalized_lines = []

            for line in lines:
                stripped = line.strip()
                if not stripped:
                    normalized_lines.append("")
                else:
                    cleaned_line = re.sub(r"[ \t]+", " ", stripped)
                    normalized_lines.append(cleaned_line)

            # Collapse excessive consecutive blank lines into a single blank line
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

            # Strip leading/trailing blank lines from the entire text
            while result_lines and result_lines[0] == "":
                result_lines.pop(0)
            while result_lines and result_lines[-1] == "":
                result_lines.pop()

            normalized_text = "\n".join(result_lines)

        os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(normalized_text)

        print(f"Successfully extracted and normalized text to {output_path}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()