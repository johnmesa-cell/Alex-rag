import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import main


class ExtractEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(main.app)
        self.pdf = b"%PDF-1.4\nsmall test"

    @patch("main.shutil.which", return_value="/usr/bin/tool")
    @patch("main.subprocess.run")
    def test_health_checks_poppler_tesseract_and_spanish(
        self, run: unittest.mock.Mock, _which: unittest.mock.Mock
    ) -> None:
        run.return_value = subprocess.CompletedProcess(
            ["tesseract", "--list-langs"], 0, b"List of available languages (2):\neng\nspa\n", b""
        )

        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "status": "ok",
                "poppler": True,
                "tesseract": True,
                "spanish_language": True,
            },
        )

    @patch("main.subprocess.run")
    def test_health_reports_missing_spanish_language(
        self, run: unittest.mock.Mock
    ) -> None:
        run.return_value = subprocess.CompletedProcess(
            ["tesseract", "--list-langs"], 0, b"List of available languages (1):\neng\n", b""
        )

        with patch("main.shutil.which", return_value="/usr/bin/tool"):
            response = self.client.get("/health")

        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.json()["detail"]["spanish_language"])

    @patch("main.extract_document")
    def test_preserves_legacy_response_fields_and_cleans_temp_files(
        self, extract_document: unittest.mock.Mock
    ) -> None:
        temp_dirs: list[Path] = []

        def extract(pdf_path: Path, temp_dir: Path, timeout: int) -> dict[str, object]:
            temp_dirs.append(temp_dir)
            self.assertTrue(pdf_path.is_file())
            self.assertEqual(timeout, main.EXTRACTION_TIMEOUT_SECONDS)
            return {
                "text": "--- PAGE 1 ---\nTexto",
                "pages": 1,
                "page_diagnostics": [],
                "summary": {
                    "pages_total": 1,
                    "pages_poppler": 1,
                    "pages_ocr": 0,
                },
            }

        extract_document.side_effect = extract
        response = self.client.post(
            "/extract",
            files={"file": ("manual.pdf", self.pdf, "application/pdf")},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(
            {key: payload[key] for key in ("success", "filename", "text", "pages")},
            {
                "success": True,
                "filename": "manual.pdf",
                "text": "--- PAGE 1 ---\nTexto",
                "pages": 1,
            },
        )
        self.assertIn("page_diagnostics", payload)
        self.assertIn("summary", payload)
        self.assertTrue(all(not path.exists() for path in temp_dirs))

    def test_rejects_non_pdf(self) -> None:
        response = self.client.post(
            "/extract",
            files={"file": ("not-pdf.pdf", b"not a PDF", "application/pdf")},
        )

        self.assertEqual(response.status_code, 400)

    @patch("main.extract_document")
    def test_rejects_upload_over_configured_limit(
        self, extract_document: unittest.mock.Mock
    ) -> None:
        with patch.object(main, "MAX_UPLOAD_SIZE_BYTES", 5):
            response = self.client.post(
                "/extract",
                files={"file": ("large.pdf", self.pdf, "application/pdf")},
            )

        self.assertEqual(response.status_code, 413)
        extract_document.assert_not_called()

    @patch("main.extract_document", side_effect=main.ExtractionError(422, "Invalid PDF"))
    def test_returns_poppler_errors_as_http_errors(
        self, _extract_document: unittest.mock.Mock
    ) -> None:
        response = self.client.post(
            "/extract",
            files={"file": ("manual.pdf", self.pdf, "application/pdf")},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
