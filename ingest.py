"""Compatibility alias: tests patch `ingest.os` and `ingest.pdfplumber`."""

import os
import sys

import pdfplumber

from src.services.pdf_text_extractor import extract_pdf_text, normalize_text

sys.modules["ingest"] = sys.modules[__name__]

__all__ = ["extract_pdf_text", "normalize_text", "os", "pdfplumber"]
