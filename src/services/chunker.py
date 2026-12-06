import hashlib
import json
import os
import re
from typing import Any


def chunk_to_json(
    text: str,
    source_file: str,
    max_chars: int = 2500,
    overlap_chars: int = 300,
    indent: int | None = 2,
) -> str:
    """Split page-marked text into chunks with metadata; return a JSON string."""
    page_marker_re = re.compile(r"^\[HALAMAN\s+(\d+)\]\s*$")
    section_re = re.compile(
        r"^(BAB\s+[IVXLCDM\d]+|BAGIAN\s+(?:KESATU|KEDUA|KETIGA|KEEMPAT|KELIMA|KEENAM|KETUJUH|KEDELAPAN|KESEMBILAN|KESEPULUH|[IVXLCDM\d]+)|Pasal\s+\d+|Menimbang|Mengingat|Memutuskan)\b.*$",
        re.IGNORECASE,
    )

    # 1. Parse lines and track active page numbers
    current_page = 1
    records: list[dict[str, Any]] = []
    for line in text.splitlines():
        match = page_marker_re.match(line.strip())
        if match:
            current_page = int(match.group(1))
            continue
        records.append({"page": current_page, "line": line})

    # 2. Group lines into logical segments based on section headings
    segments: list[dict[str, Any]] = []
    current_lines: list[str] = []
    current_pages: list[int] = []
    current_section: str | None = None

    for rec in records:
        line = rec["line"]
        page = rec["page"]
        stripped = line.strip()

        if section_re.match(stripped) and current_lines:
            content = "\n".join(current_lines).strip()
            if content:
                segments.append(
                    {
                        "text": content,
                        "page_start": min(current_pages) if current_pages else 1,
                        "page_end": max(current_pages) if current_pages else 1,
                        "section": current_section,
                    }
                )
            current_lines = []
            current_pages = []
            current_section = stripped

        current_lines.append(line)
        current_pages.append(page)

    if current_lines:
        content = "\n".join(current_lines).strip()
        if content:
            segments.append(
                {
                    "text": content,
                    "page_start": min(current_pages) if current_pages else 1,
                    "page_end": max(current_pages) if current_pages else 1,
                    "section": current_section,
                }
            )

    # 3. Split large segments with hierarchical separators & overlap, then build chunks
    chunks: list[dict[str, Any]] = []
    chunk_index = 0
    base_name = os.path.basename(source_file)
    stem, _ = os.path.splitext(base_name)

    for seg in segments:
        seg_text = seg["text"]
        if len(seg_text) <= max_chars:
            parts = [seg_text]
            strategy = "section_or_block"
        else:
            separators = ["\n\n", "\n", ". ", " "]
            chosen_sep = ""
            for sep in separators:
                if sep in seg_text:
                    chosen_sep = sep
                    break

            pieces: list[str] = []
            if chosen_sep:
                raw_parts = seg_text.split(chosen_sep)
                buffer = ""
                for idx, part in enumerate(raw_parts):
                    candidate = part + chosen_sep if idx < len(raw_parts) - 1 else part
                    if len(buffer) + len(candidate) <= max_chars:
                        buffer += candidate
                    else:
                        if buffer.strip():
                            pieces.append(buffer.strip())
                        if len(candidate) > max_chars:
                            step = max(1, max_chars - overlap_chars)
                            for i in range(0, len(candidate), step):
                                piece = candidate[i : i + max_chars].strip()
                                if piece:
                                    pieces.append(piece)
                            buffer = ""
                        else:
                            buffer = candidate
                if buffer.strip():
                    pieces.append(buffer.strip())
            else:
                step = max(1, max_chars - overlap_chars)
                for i in range(0, len(seg_text), step):
                    piece = seg_text[i : i + max_chars].strip()
                    if piece:
                        pieces.append(piece)

            if overlap_chars > 0 and len(pieces) > 1:
                parts = [pieces[0]]
                for i in range(1, len(pieces)):
                    prev_tail = pieces[i - 1][-overlap_chars:].strip()
                    combined = (
                        f"{prev_tail}\n{pieces[i]}".strip() if prev_tail else pieces[i]
                    )
                    if len(combined) > max_chars + overlap_chars:
                        combined = pieces[i]
                    parts.append(combined)
            else:
                parts = pieces

            strategy = "recursive_overlap"

        for part in parts:
            digest = hashlib.sha1(
                f"{source_file}:{chunk_index}:{part[:80]}".encode("utf-8")
            ).hexdigest()[:10]
            chunks.append(
                {
                    "chunk_id": f"{stem}_{chunk_index:04d}_{digest}",
                    "text": part,
                    "metadata": {
                        "source_file": base_name,
                        "page_start": seg["page_start"],
                        "page_end": seg["page_end"],
                        "section": seg["section"],
                        "strategy": strategy,
                        "chunk_index": chunk_index,
                    },
                }
            )
            chunk_index += 1

    return json.dumps(chunks, ensure_ascii=False, indent=indent)
