from __future__ import annotations

import io
from dataclasses import dataclass

import fitz
import pytesseract
from PIL import Image


@dataclass(frozen=True)
class OcrPageResult:
    page_number: int
    text: str
    mean_confidence: float
    word_count: int
    error: str | None = None


@dataclass(frozen=True)
class OcrExtractionResult:
    pages: list[OcrPageResult]
    succeeded: bool
    error_message: str | None = None


def run_ocr_on_pages(
    pdf_path: str,
    page_numbers: list[int],
    dpi: int = 150,
    language: str = "eng",
) -> OcrExtractionResult:
    if not page_numbers:
        return OcrExtractionResult(pages=[], succeeded=True)

    doc = fitz.open(pdf_path)
    results: list[OcrPageResult] = []
    try:
        for page_num in page_numbers:
            page = doc.load_page(page_num - 1)
            pix = page.get_pixmap(dpi=dpi)
            img_bytes = pix.tobytes("png")
            pix = None  # release buffer promptly

            with Image.open(io.BytesIO(img_bytes)) as img:
                try:
                    data = pytesseract.image_to_data(
                        img,
                        lang=language,
                        output_type=pytesseract.Output.DICT,
                    )
                    words: list[str] = []
                    confs: list[float] = []
                    for text_val, conf_val in zip(data.get("text", []), data.get("conf", [])):
                        t = (text_val or "").strip()
                        if t:
                            words.append(t)
                            try:
                                c = float(conf_val)
                                if c >= 0:
                                    confs.append(c)
                            except (ValueError, TypeError):
                                pass

                    raw_text = pytesseract.image_to_string(img, lang=language) or ""
                    mean_conf = (sum(confs) / len(confs) / 100.0) if confs else 0.60
                    mean_conf = max(0.0, min(1.0, round(mean_conf, 3)))
                    results.append(
                        OcrPageResult(
                            page_number=page_num,
                            text=raw_text,
                            mean_confidence=mean_conf,
                            word_count=len(words),
                        )
                    )
                except Exception as exc:
                    results.append(
                        OcrPageResult(
                            page_number=page_num,
                            text="",
                            mean_confidence=0.0,
                            word_count=0,
                            error=f"OCR failed on page {page_num}: {exc.__class__.__name__}",
                        )
                    )
                    return OcrExtractionResult(
                        pages=results,
                        succeeded=False,
                        error_message=f"Tesseract OCR unavailable or failed: {exc}",
                    )
        return OcrExtractionResult(pages=results, succeeded=True)
    finally:
        doc.close()
