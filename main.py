#!/usr/bin/env python3
"""CLI entry point for PDF extraction and RAG pipeline."""

import argparse
import os
import sys

from src.pdf_text_extractor import extract_pdf_text


def resolve_output_path(pdf_path: str, output_arg: str | None) -> str:
    """Determine output file path from CLI flag or default to <pdf_name>.txt."""
    if output_arg:
        return output_arg
    base, _ = os.path.splitext(pdf_path)
    return f"{base}.txt"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract and normalize text from a PDF file."
    )
    parser.add_argument("pdf_path", help="Path to the input PDF file")
    parser.add_argument(
        "-o",
        "--output",
        help="Path to the output text file (default: <pdf_filename>.txt)",
    )
    args = parser.parse_args()

    output_path = resolve_output_path(args.pdf_path, args.output)

    try:
        print(f"Extracting text from {args.pdf_path}...")
        extracted_text = extract_pdf_text(args.pdf_path)

        output_dir = os.path.dirname(os.path.abspath(output_path))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(extracted_text)

        print(f"Successfully saved output to {output_path}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()