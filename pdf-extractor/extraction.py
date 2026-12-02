import logging
import re
import subprocess
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


PAGE_DPI = 300
OCR_LANGUAGE = "spa"
POPPLER_CHUNK_SIZE = 64 * 1024
PROGRESS_LOG_INTERVAL = 10
MIN_VISIBLE_CHARS = 15
MIN_LETTERS = 8
MIN_SUSPICIOUS_WORD_CHARS = 8
MAX_SPANISH_VOWEL_RATIO = 0.15
MIN_TEXT_FOR_SYMBOL_RATIO = 30
HIGH_NON_ALPHABETIC_RATIO = 0.65
OCR_SCORE_THRESHOLD = 0.6
MOJIBAKE_PATTERN = re.compile(r"(?:Ã.|Â.|â€|ï¿½|�)", re.IGNORECASE)
WORD_PATTERN = re.compile(r"[^\W\d_]+", re.UNICODE)
VOWELS = frozenset("aeiouáéíóúü")

logger = logging.getLogger("uvicorn.error")


class ExtractionError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass(frozen=True)
class QualityAssessment:
    label: str
    score: float
    needs_ocr: bool
    reasons: list[str]


def assess_text_quality(text: str) -> QualityAssessment:
    visible = [char for char in text if not char.isspace()]
    letters = [char for char in visible if char.isalpha()]
    reasons: list[str] = []
    score = 0.0

    if len(visible) < MIN_VISIBLE_CHARS or len(letters) < MIN_LETTERS:
        reasons.append("empty_or_nearly_empty")
        score = 1.0

    unexpected_controls = [
        char
        for char in text
        if unicodedata.category(char) in {"Cc", "Cs", "Co"}
        and char not in "\t\n\r\f"
    ]
    if unexpected_controls:
        reasons.append("unexpected_control_characters")
        score = max(score, 0.85)

    if MOJIBAKE_PATTERN.search(text):
        reasons.append("possible_mojibake")
        score = max(score, 0.85)

    suspicious_words = [
        word
        for word in WORD_PATTERN.findall(text)
        if len(word) >= 6
        and not word.isupper()
        and re.search(r"q(?!u)", word, re.IGNORECASE)
    ]
    if suspicious_words:
        reasons.append("suspicious_letter_sequences")
        score = max(score, 0.7)

    low_vowel_words = [
        word
        for word in WORD_PATTERN.findall(text)
        if len(word) >= MIN_SUSPICIOUS_WORD_CHARS
        and sum(char.lower() in VOWELS for char in word) / len(word)
        <= MAX_SPANISH_VOWEL_RATIO
    ]
    if low_vowel_words:
        reasons.append("low_vowel_ratio")
        score = max(score, 0.7)

    if re.search(r"(?<=[^\W\d_])[¿¡�](?=[^\W\d_])", text, re.UNICODE):
        reasons.append("unexpected_glyph_inside_word")
        score = max(score, 0.85)

    if len(visible) >= MIN_TEXT_FOR_SYMBOL_RATIO:
        non_alphabetic_ratio = 1 - (len(letters) / len(visible))
        if non_alphabetic_ratio > HIGH_NON_ALPHABETIC_RATIO:
            reasons.append("high_non_alphabetic_ratio")
            score = max(score, 0.25)

    needs_ocr = score >= OCR_SCORE_THRESHOLD
    label = "empty" if "empty_or_nearly_empty" in reasons else (
        "suspect" if needs_ocr else "good"
    )
    return QualityAssessment(label, round(score, 2), needs_ocr, reasons)


def _quality_details(quality: QualityAssessment) -> dict[str, object]:
    return {
        "label": quality.label,
        "score": quality.score,
        "needs_ocr": quality.needs_ocr,
        "reasons": quality.reasons,
    }


def _remaining_seconds(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise ExtractionError(504, "Document processing timed out")
    return remaining


def _run(command: list[str], deadline: float, tool_name: str) -> subprocess.CompletedProcess[bytes]:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            timeout=_remaining_seconds(deadline),
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        logger.error("%s exceeded the PDF extraction deadline", tool_name)
        raise ExtractionError(504, "Document processing timed out") from exc
    except OSError as exc:
        logger.exception("%s could not be started", tool_name)
        raise ExtractionError(503, f"{tool_name} is unavailable") from exc
    return result


def _page_count(pdf_path: Path, deadline: float) -> int:
    result = _run(["pdfinfo", str(pdf_path)], deadline, "Poppler")
    if result.returncode != 0:
        raise ExtractionError(422, "Poppler could not read this PDF")

    output = result.stdout.decode("utf-8", errors="replace")
    match = re.search(r"^Pages:\s+(\d+)\s*$", output, re.MULTILINE)
    if not match or int(match.group(1)) < 1:
        logger.error("Poppler did not report a valid PDF page count")
        raise ExtractionError(422, "Could not determine the PDF page count")
    return int(match.group(1))


def _extract_poppler_page(pdf_path: Path, page: int, deadline: float) -> str:
    result = _run(
        [
            "pdftotext",
            "-f",
            str(page),
            "-l",
            str(page),
            "-layout",
            "-enc",
            "UTF-8",
            str(pdf_path),
            "-",
        ],
        deadline,
        "Poppler",
    )
    if result.returncode != 0:
        logger.error("Poppler could not extract PDF page %d", page)
        raise ExtractionError(422, f"Poppler could not extract page {page}")
    return result.stdout.decode("utf-8", errors="replace").rstrip("\f")


def _extract_poppler_document(
    pdf_path: Path,
    output_path: Path,
    deadline: float,
) -> None:
    logger.info("Starting full-document Poppler extraction")
    started_at = time.monotonic()
    result = _run(
        [
            "pdftotext",
            "-layout",
            "-enc",
            "UTF-8",
            str(pdf_path),
            str(output_path),
        ],
        deadline,
        "Poppler",
    )
    if result.returncode != 0:
        logger.error("Poppler failed to extract the full PDF")
        raise ExtractionError(422, "Poppler could not extract text from this PDF")
    logger.info(
        "Full-document Poppler extraction completed in %.2f seconds",
        time.monotonic() - started_at,
    )


def _poppler_output_page_count(output_path: Path, deadline: float) -> int | None:
    if not output_path.is_file():
        return None

    form_feeds = 0
    last_byte = b""
    with output_path.open("rb") as output_file:
        while chunk := output_file.read(POPPLER_CHUNK_SIZE):
            _remaining_seconds(deadline)
            form_feeds += chunk.count(b"\f")
            last_byte = chunk[-1:]

    _remaining_seconds(deadline)
    has_terminal_form_feed = last_byte == b"\f"
    return form_feeds + 1 - int(has_terminal_form_feed)


def _iter_poppler_pages(
    output_path: Path,
    expected_pages: int,
    deadline: float,
) -> Iterator[str]:
    page_buffer = bytearray()
    emitted_pages = 0

    with output_path.open("rb") as output_file:
        while chunk := output_file.read(POPPLER_CHUNK_SIZE):
            _remaining_seconds(deadline)
            pieces = chunk.split(b"\f")
            for piece in pieces[:-1]:
                _remaining_seconds(deadline)
                page_buffer.extend(piece)
                yield page_buffer.decode("utf-8", errors="replace")
                emitted_pages += 1
                page_buffer.clear()
            page_buffer.extend(pieces[-1])

    _remaining_seconds(deadline)
    if emitted_pages < expected_pages:
        yield page_buffer.decode("utf-8", errors="replace")
        emitted_pages += 1

    if emitted_pages != expected_pages:
        raise ExtractionError(
            422,
            "Poppler output page count changed while reading the temporary file",
        )


def _assess_poppler_pages(
    page_texts: Iterator[str],
    deadline: float,
    total_pages: int,
) -> list[QualityAssessment]:
    qualities: list[QualityAssessment] = []
    for page, page_text in enumerate(page_texts, start=1):
        _remaining_seconds(deadline)
        qualities.append(assess_text_quality(page_text))
        if (
            page == 1
            or page % PROGRESS_LOG_INTERVAL == 0
            or page == total_pages
        ):
            logger.info("Poppler quality progress: page %d/%d", page, total_pages)
    return qualities


def _extract_poppler_pages_individually(
    pdf_path: Path,
    pages: int,
    deadline: float,
) -> list[str]:
    logger.warning("Falling back to individual Poppler page extraction")
    _remaining_seconds(deadline)
    extracted: list[str] = []
    for page in range(1, pages + 1):
        if page == 1 or page % PROGRESS_LOG_INTERVAL == 0 or page == pages:
            logger.info("Poppler fallback progress: page %d/%d", page, pages)
        extracted.append(_extract_poppler_page(pdf_path, page, deadline))
    return extracted


def _extract_ocr_page(
    pdf_path: Path,
    page: int,
    temp_dir: Path,
    deadline: float,
) -> str:
    image_prefix = temp_dir / f"page-{page:04d}"
    image_path = image_prefix.with_suffix(".png")
    try:
        conversion = _run(
            [
                "pdftoppm",
                "-f",
                str(page),
                "-l",
                str(page),
                "-r",
                str(PAGE_DPI),
                "-singlefile",
                "-png",
                str(pdf_path),
                str(image_prefix),
            ],
            deadline,
            "Poppler page converter",
        )
        if conversion.returncode != 0:
            logger.error("Poppler could not render PDF page %d", page)
            raise ExtractionError(422, f"Poppler could not render page {page}")
        if not image_path.is_file():
            logger.error("Poppler produced no image for PDF page %d", page)
            raise ExtractionError(422, f"Poppler did not produce an image for page {page}")

        result = _run(
            ["tesseract", str(image_path), "stdout", "-l", OCR_LANGUAGE, "--psm", "3"],
            deadline,
            "Tesseract",
        )
        if result.returncode != 0:
            logger.error("Tesseract could not process PDF page %d", page)
            raise ExtractionError(502, f"Tesseract could not process page {page}")
        return result.stdout.decode("utf-8", errors="replace").strip()
    finally:
        image_path.unlink(missing_ok=True)


def extract_document(
    pdf_path: Path,
    temp_dir: Path,
    timeout_seconds: int,
) -> dict[str, object]:
    started_at = time.monotonic()
    deadline = started_at + timeout_seconds
    poppler_output = temp_dir / "poppler-output.txt"
    logger.info("PDF extraction started")

    try:
        pages = _page_count(pdf_path, deadline)
        logger.info("PDF pages detected: %d", pages)
        _extract_poppler_document(pdf_path, poppler_output, deadline)

        extracted_page_count = _poppler_output_page_count(poppler_output, deadline)
        individual_pages: list[str] | None = None
        if extracted_page_count is None or extracted_page_count != pages:
            logger.warning(
                "Poppler page count mismatch: pdfinfo=%d, extracted=%s",
                pages,
                extracted_page_count if extracted_page_count is not None else "unknown",
            )
            individual_pages = _extract_poppler_pages_individually(
                pdf_path,
                pages,
                deadline,
            )
            poppler_qualities = _assess_poppler_pages(
                iter(individual_pages),
                deadline,
                pages,
            )
        else:
            poppler_qualities = _assess_poppler_pages(
                _iter_poppler_pages(poppler_output, pages, deadline),
                deadline,
                pages,
            )

        ocr_pages = sum(quality.needs_ocr for quality in poppler_qualities)
        logger.info(
            "Poppler quality assessment complete: %d/%d pages require OCR",
            ocr_pages,
            pages,
        )

        page_texts = (
            iter(individual_pages)
            if individual_pages is not None
            else _iter_poppler_pages(poppler_output, pages, deadline)
        )
        extracted_pages: list[str] = []
        diagnostics: list[dict[str, object]] = []
        actual_ocr_pages = 0

        for page, (poppler_text, poppler_quality) in enumerate(
            zip(page_texts, poppler_qualities),
            start=1,
        ):
            _remaining_seconds(deadline)
            if (
                page == 1
                or page % PROGRESS_LOG_INTERVAL == 0
                or page == pages
            ):
                logger.info("PDF extraction progress: page %d/%d", page, pages)

            ocr_quality: QualityAssessment | None = None
            needs_review = False
            if poppler_quality.needs_ocr:
                logger.info("Starting OCR for PDF page %d/%d", page, pages)
                ocr_started_at = time.monotonic()
                try:
                    page_text = _extract_ocr_page(
                        pdf_path,
                        page,
                        temp_dir,
                        deadline,
                    )
                except ExtractionError as exc:
                    logger.error(
                        "OCR failed for PDF page %d/%d: %s",
                        page,
                        pages,
                        exc.detail,
                    )
                    raise
                finally:
                    logger.info(
                        "OCR attempt ended for PDF page %d/%d in %.2f seconds",
                        page,
                        pages,
                        time.monotonic() - ocr_started_at,
                    )
                actual_ocr_pages += 1
                ocr_quality = assess_text_quality(page_text)
                needs_review = ocr_quality.needs_ocr
                method = "ocr_review" if needs_review else "ocr"
                logger.info(
                    "OCR quality evaluation finished for PDF page %d/%d (method=%s)",
                    page,
                    pages,
                    method,
                )
            else:
                page_text = poppler_text
                method = "poppler"

            extracted_pages.append(f"--- PAGE {page} ---\n{page_text}")
            diagnostics.append(
                {
                    "page": page,
                    "method": method,
                    "ocr_applied": ocr_quality is not None,
                    "needs_review": needs_review,
                    "poppler_quality": _quality_details(poppler_quality),
                    "ocr_quality": (
                        _quality_details(ocr_quality)
                        if ocr_quality is not None
                        else None
                    ),
                    "quality": poppler_quality.label,
                    "quality_score": poppler_quality.score,
                    "quality_reasons": poppler_quality.reasons,
                }
            )

        logger.info(
            "PDF extraction completed: %d pages, %d OCR pages",
            pages,
            actual_ocr_pages,
        )
        _remaining_seconds(deadline)
        final_text = "\n\n".join(extracted_pages)
        _remaining_seconds(deadline)
        return {
            "text": final_text,
            "pages": pages,
            "page_diagnostics": diagnostics,
            "summary": {
                "pages_total": pages,
                "pages_poppler": pages - actual_ocr_pages,
                "pages_ocr": actual_ocr_pages,
            },
        }
    except ExtractionError as exc:
        logger.error("PDF extraction failed: %s", exc.detail)
        raise
    except OSError:
        logger.exception("PDF extraction failed during temporary file I/O")
        raise
    finally:
        poppler_output.unlink(missing_ok=True)
        logger.info(
            "PDF extraction finished in %.2f seconds",
            time.monotonic() - started_at,
        )
