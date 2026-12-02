import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile

from extraction import ExtractionError, extract_document


def positive_int_env(name: str, default: int) -> int:
    value = int(os.getenv(name, str(default)))
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


MAX_UPLOAD_SIZE_BYTES = positive_int_env("PDF_MAX_UPLOAD_SIZE_MB", 50) * 1024 * 1024
EXTRACTION_TIMEOUT_SECONDS = positive_int_env("PDF_EXTRACTION_TIMEOUT_SECONDS", 3200)
CHUNK_SIZE = 1024 * 1024
PDF_SIGNATURE = b"%PDF-"

app = FastAPI(title="PDF Extractor")


@app.get("/health")
def health() -> dict[str, object]:
    poppler = all(shutil.which(tool) for tool in ("pdftotext", "pdfinfo", "pdftoppm"))
    tesseract = shutil.which("tesseract") is not None
    spanish = False
    try:
        if tesseract:
            result = subprocess.run(
                ["tesseract", "--list-langs"],
                capture_output=True,
                timeout=5,
                check=False,
            )
            languages = result.stdout.decode("utf-8", errors="replace").splitlines()
            spanish = result.returncode == 0 and "spa" in languages
    except (OSError, subprocess.TimeoutExpired):
        spanish = False

    healthy = poppler and tesseract and spanish
    if not healthy:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "degraded",
                "poppler": poppler,
                "tesseract": tesseract,
                "spanish_language": spanish,
            },
        )
    return {
        "status": "ok",
        "poppler": poppler,
        "tesseract": tesseract,
        "spanish_language": spanish,
    }


@app.post("/extract")
def extract(file: UploadFile = File(...)) -> dict[str, object]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="A PDF file is required")

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "document.pdf"
            size = 0
            signature = b""

            with pdf_path.open("wb") as pdf_file:
                while chunk := file.file.read(CHUNK_SIZE):
                    size += len(chunk)
                    if size > MAX_UPLOAD_SIZE_BYTES:
                        raise HTTPException(status_code=413, detail="PDF exceeds the upload size limit")
                    if not signature:
                        signature = chunk[: len(PDF_SIGNATURE)]
                    pdf_file.write(chunk)

            if signature != PDF_SIGNATURE:
                raise HTTPException(status_code=400, detail="Uploaded file is not a PDF")

            try:
                extracted = extract_document(
                    pdf_path,
                    Path(temp_dir),
                    EXTRACTION_TIMEOUT_SECONDS,
                )
            except ExtractionError as exc:
                raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

            return {
                "success": True,
                "filename": file.filename,
                **extracted,
            }
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Could not process the uploaded PDF") from exc
    finally:
        file.file.close()
