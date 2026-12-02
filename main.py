#!/usr/bin/env python3
"""CLI entry point for PDF extraction and chunking into a JSON text file."""

import argparse
import os
import sys

from src.chunker import chunk_to_json
from src.pdf_text_extractor import extract_pdf_text


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract PDF text and write structured JSON chunks into a .txt file."
    )
    parser.add_argument("pdf_path", help="Path to the input PDF file")
    parser.add_argument(
        "-o",
        "--output",
        help="Path to the output .txt file (default: <pdf_filename>_chunks.txt)",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=2500,
        help="Maximum characters per chunk (default: 2500)",
    )
    parser.add_argument(
        "--overlap-chars",
        type=int,
        default=300,
        help="Character overlap when splitting long sections (default: 300)",
    )
    args = parser.parse_args()

    if args.output:
        output_path = args.output
    else:
        base, _ = os.path.splitext(args.pdf_path)
        output_path = f"{base}_chunks.txt"

    try:
        print(f"Extracting text from {args.pdf_path}...")
        extracted_text = extract_pdf_text(args.pdf_path)

        print("Chunking extracted text...")
        chunks_json = chunk_to_json(
            text=extracted_text,
            source_file=args.pdf_path,
            max_chars=args.max_chars,
            overlap_chars=args.overlap_chars,
            indent=4,
        )

        output_dir = os.path.dirname(os.path.abspath(output_path))
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(chunks_json)

        print(f"Successfully wrote JSON chunks to {output_path}")
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()