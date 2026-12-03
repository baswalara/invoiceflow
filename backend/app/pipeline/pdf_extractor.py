from __future__ import annotations

from dataclasses import dataclass

import fitz


@dataclass(frozen=True)
class PageText:
    page_number: int
    text: str
    char_count: int
    has_images: bool


@dataclass(frozen=True)
class NativeExtractionResult:
    page_count: int
    pages: list[PageText]
    total_chars: int
    needs_ocr_pages: list[int]


def extract_native_text(pdf_path: str, min_chars_per_page: int = 40) -> NativeExtractionResult:
    doc = fitz.open(pdf_path)
    pages: list[PageText] = []
    needs_ocr: list[int] = []
    try:
        for idx in range(doc.page_count):
            page = doc.load_page(idx)
            raw_text = page.get_text("text") or ""
            meaningful_chars = len("".join(raw_text.split()))
            has_images = len(page.get_images(full=False)) > 0
            page_num = idx + 1
            pages.append(
                PageText(
                    page_number=page_num,
                    text=raw_text,
                    char_count=meaningful_chars,
                    has_images=has_images,
                )
            )
            if meaningful_chars < min_chars_per_page:
                needs_ocr.append(page_num)
        total_chars = sum(p.char_count for p in pages)
        return NativeExtractionResult(
            page_count=doc.page_count,
            pages=pages,
            total_chars=total_chars,
            needs_ocr_pages=needs_ocr,
        )
    finally:
        doc.close()
