import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from extraction import (
    ExtractionError,
    assess_text_quality,
    extract_document,
)


class TextQualityTests(unittest.TestCase):
    def test_accepts_well_formed_spanish_text(self) -> None:
        result = assess_text_quality(
            "El manual explica los primeros auxilios y la atención inicial."
        )

        self.assertFalse(result.needs_ocr)
        self.assertEqual(result.label, "good")

    def test_flags_empty_and_corrupted_text(self) -> None:
        empty = assess_text_quality("")
        corrupted = assess_text_quality("DWHQFLyQ y otras palabras con codificación incorrecta")
        shifted_word = assess_text_quality("SURFHGLPLHQWRV")

        self.assertTrue(empty.needs_ocr)
        self.assertEqual(empty.label, "empty")
        self.assertTrue(corrupted.needs_ocr)
        self.assertIn("suspicious_letter_sequences", corrupted.reasons)
        self.assertTrue(shifted_word.needs_ocr)
        self.assertIn("low_vowel_ratio", shifted_word.reasons)

    def test_detects_generic_caesar_like_encoding_pattern(self) -> None:
        source = "tratamiento"
        shifted = "".join(
            chr((ord(char) - ord("a") + 3) % 26 + ord("a"))
            for char in source
        ).upper()

        result = assess_text_quality(shifted)

        self.assertTrue(result.needs_ocr)
        self.assertIn("low_vowel_ratio", result.reasons)

    def test_detects_unexpected_glyph_inside_word(self) -> None:
        result = assess_text_quality("Los JUi¿FRV aparecen deformados en este texto.")

        self.assertTrue(result.needs_ocr)
        self.assertIn("unexpected_glyph_inside_word", result.reasons)

    def test_legitimate_spanish_numbers_abbreviations_and_symbols_pass(self) -> None:
        result = assess_text_quality(
            "Administre 5 ml (p. ej., solución RCP), mida 37 °C y repita 2 veces."
        )

        self.assertFalse(result.needs_ocr)
        self.assertEqual(result.label, "good")

    def test_does_not_flag_symbol_heavy_text_by_itself(self) -> None:
        result = assess_text_quality("Tabla 1: 10 mg | 20 mg | 30 mg; código A/B-C.")

        self.assertFalse(result.needs_ocr)


class HybridExtractionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_context = tempfile.TemporaryDirectory()
        self.temp_dir = Path(self.temp_context.name)
        self.pdf_path = self.temp_dir / "input.pdf"
        self.pdf_path.write_bytes(b"%PDF-1.4\n")
        self.external_temp = self.temp_dir / "work"
        self.external_temp.mkdir()
        self.ocr_text = "Texto recuperado mediante OCR.\n"

    def tearDown(self) -> None:
        self.temp_context.cleanup()

    def poppler_and_ocr(self, command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        if command[0] == "pdfinfo":
            return subprocess.CompletedProcess(command, 0, b"Pages:          3\n", b"")
        if command[0] == "pdftotext":
            texts = {
                1: "El manual explica los primeros auxilios y la atención inicial.\n",
                2: "DWHQFLyQ y texto con errores de codificación.\n",
                3: "",
            }
            if "-f" not in command:
                Path(command[-1]).write_bytes(
                    b"\f".join(text.encode("utf-8") for text in texts.values())
                    + b"\f"
                )
                return subprocess.CompletedProcess(command, 0, b"", b"")

            page = int(command[command.index("-f") + 1])
            return subprocess.CompletedProcess(
                command, 0, texts[page].encode("utf-8"), b""
            )
        if command[0] == "pdftoppm":
            Path(command[-1] + ".png").write_bytes(b"test image")
            return subprocess.CompletedProcess(command, 0, b"", b"")
        if command[0] == "tesseract":
            return subprocess.CompletedProcess(
                command, 0, self.ocr_text.encode("utf-8"), b""
            )
        self.fail(f"Unexpected command: {command[0]}")

    @patch("extraction.subprocess.run")
    def test_ocr_only_replaces_suspect_pages_and_preserves_order(
        self, run: unittest.mock.Mock
    ) -> None:
        temp_paths: list[Path] = []

        def record_command(
            command: list[str], **kwargs: object
        ) -> subprocess.CompletedProcess[bytes]:
            if command[0] == "pdftoppm":
                temp_paths.append(Path(command[-1] + ".png"))
            return self.poppler_and_ocr(command, **kwargs)

        run.side_effect = record_command
        with self.assertLogs("uvicorn.error", level="INFO") as captured_logs:
            result = extract_document(self.pdf_path, self.external_temp, 30)

        self.assertIn("--- PAGE 1 ---\nEl manual", result["text"])
        self.assertIn("--- PAGE 2 ---\nTexto recuperado mediante OCR.", result["text"])
        self.assertIn("--- PAGE 3 ---\nTexto recuperado mediante OCR.", result["text"])
        self.assertLess(
            result["text"].index("--- PAGE 1 ---"),
            result["text"].index("--- PAGE 2 ---"),
        )
        self.assertLess(
            result["text"].index("--- PAGE 2 ---"),
            result["text"].index("--- PAGE 3 ---"),
        )
        self.assertEqual(result["pages"], 3)
        self.assertEqual(result["summary"]["pages_poppler"], 1)
        self.assertEqual(result["summary"]["pages_ocr"], 2)
        self.assertEqual(
            [page["method"] for page in result["page_diagnostics"]],
            ["poppler", "ocr", "ocr"],
        )
        self.assertFalse(result["page_diagnostics"][0]["ocr_applied"])
        self.assertTrue(result["page_diagnostics"][1]["ocr_applied"])
        self.assertFalse(result["page_diagnostics"][1]["needs_review"])
        self.assertEqual(
            result["page_diagnostics"][1]["poppler_quality"]["label"], "suspect"
        )
        self.assertEqual(
            result["page_diagnostics"][1]["ocr_quality"]["label"], "good"
        )
        self.assertIsNone(result["page_diagnostics"][0]["ocr_quality"])
        pdftotext_calls = [
            call.args[0]
            for call in run.call_args_list
            if call.args[0][0] == "pdftotext"
        ]
        self.assertEqual(len(pdftotext_calls), 1)
        self.assertEqual(pdftotext_calls[0][1:4], ["-layout", "-enc", "UTF-8"])
        self.assertEqual(len(result["page_diagnostics"]), 3)
        self.assertEqual(
            result["page_diagnostics"][2]["poppler_quality"]["label"], "empty"
        )
        self.assertTrue(result["page_diagnostics"][2]["ocr_applied"])
        self.assertIn(
            "--- PAGE 1 ---\nEl manual explica los primeros auxilios",
            result["text"],
        )
        self.assertTrue(all(not path.exists() for path in temp_paths))
        self.assertFalse((self.external_temp / "poppler-output.txt").exists())
        logs = "\n".join(captured_logs.output)
        self.assertIn("Starting full-document Poppler extraction", logs)
        self.assertIn("Starting OCR for PDF page 2/3", logs)
        self.assertNotIn("El manual explica", logs)

    @patch("extraction.subprocess.run")
    def test_page_count_mismatch_falls_back_to_individual_extraction(
        self, run: unittest.mock.Mock
    ) -> None:
        pages = {
            1: "Primera página con texto correcto.\n",
            2: "Segunda página con texto correcto.\n",
            3: "Tercera página con texto correcto.\n",
        }

        def mismatch_then_fallback(
            command: list[str], **_kwargs: object
        ) -> subprocess.CompletedProcess[bytes]:
            if command[0] == "pdfinfo":
                return subprocess.CompletedProcess(command, 0, b"Pages: 3\n", b"")
            if command[0] == "pdftotext" and "-f" not in command:
                Path(command[-1]).write_bytes(b"Only one extracted page")
                return subprocess.CompletedProcess(command, 0, b"", b"")
            if command[0] == "pdftotext":
                page = int(command[command.index("-f") + 1])
                return subprocess.CompletedProcess(
                    command, 0, pages[page].encode("utf-8"), b""
                )
            self.fail(f"Unexpected command: {command[0]}")

        run.side_effect = mismatch_then_fallback
        result = extract_document(self.pdf_path, self.external_temp, 30)

        pdftotext_calls = [
            call.args[0]
            for call in run.call_args_list
            if call.args[0][0] == "pdftotext"
        ]
        self.assertEqual(len(pdftotext_calls), 4)
        self.assertEqual(
            [diagnostic["page"] for diagnostic in result["page_diagnostics"]],
            [1, 2, 3],
        )
        self.assertIn("--- PAGE 1 ---\nPrimera página", result["text"])
        self.assertIn("--- PAGE 2 ---\nSegunda página", result["text"])
        self.assertIn("--- PAGE 3 ---\nTercera página", result["text"])
        self.assertEqual(result["summary"]["pages_ocr"], 0)
        self.assertFalse((self.external_temp / "poppler-output.txt").exists())

    @patch("extraction.subprocess.run")
    def test_multiple_pages_without_terminal_form_feed_keep_their_order(
        self, run: unittest.mock.Mock
    ) -> None:
        pages = [
            "Primera página con texto correcto.\n",
            "Segunda página con texto correcto.\n",
            "Tercera página con texto correcto.\n",
        ]

        def extract_without_terminal_form_feed(
            command: list[str], **_kwargs: object
        ) -> subprocess.CompletedProcess[bytes]:
            if command[0] == "pdfinfo":
                return subprocess.CompletedProcess(command, 0, b"Pages: 3\n", b"")
            if command[0] == "pdftotext":
                Path(command[-1]).write_bytes(
                    "\f".join(pages).encode("utf-8")
                )
                return subprocess.CompletedProcess(command, 0, b"", b"")
            self.fail(f"Unexpected command: {command[0]}")

        run.side_effect = extract_without_terminal_form_feed
        with patch("extraction.POPPLER_CHUNK_SIZE", 16):
            result = extract_document(self.pdf_path, self.external_temp, 30)

        self.assertEqual(result["pages"], 3)
        self.assertEqual(len(result["page_diagnostics"]), 3)
        self.assertIn("--- PAGE 1 ---\nPrimera página", result["text"])
        self.assertIn("--- PAGE 2 ---\nSegunda página", result["text"])
        self.assertIn("--- PAGE 3 ---\nTercera página", result["text"])
        self.assertEqual(
            sum(call.args[0][0] == "pdftotext" for call in run.call_args_list),
            1,
        )
        self.assertFalse((self.external_temp / "poppler-output.txt").exists())

    @patch("extraction.subprocess.run")
    def test_fallback_failure_returns_controlled_error_and_cleans_output(
        self, run: unittest.mock.Mock
    ) -> None:
        def fail_fallback(
            command: list[str], **_kwargs: object
        ) -> subprocess.CompletedProcess[bytes]:
            if command[0] == "pdfinfo":
                return subprocess.CompletedProcess(command, 0, b"Pages: 3\n", b"")
            if command[0] == "pdftotext" and "-f" not in command:
                Path(command[-1]).write_bytes(b"Mismatch")
                return subprocess.CompletedProcess(command, 0, b"", b"")
            if command[0] == "pdftotext":
                page = int(command[command.index("-f") + 1])
                if page == 2:
                    return subprocess.CompletedProcess(command, 1, b"", b"page failure")
                return subprocess.CompletedProcess(
                    command, 0, b"Valid page text for fallback.\n", b""
                )
            self.fail(f"Unexpected command: {command[0]}")

        run.side_effect = fail_fallback

        with self.assertRaises(ExtractionError) as error:
            extract_document(self.pdf_path, self.external_temp, 30)

        self.assertEqual(error.exception.status_code, 422)
        self.assertIn("page 2", error.exception.detail)
        self.assertFalse((self.external_temp / "poppler-output.txt").exists())

    @patch("extraction.subprocess.run")
    @patch("extraction.time.monotonic")
    def test_fallback_uses_remaining_global_timeout(
        self,
        monotonic: unittest.mock.Mock,
        run: unittest.mock.Mock,
    ) -> None:
        clock = {"now": 0.0}
        monotonic.side_effect = lambda: clock["now"]

        def exhaust_deadline(
            command: list[str], **_kwargs: object
        ) -> subprocess.CompletedProcess[bytes]:
            if command[0] == "pdfinfo":
                return subprocess.CompletedProcess(command, 0, b"Pages: 3\n", b"")
            if command[0] == "pdftotext" and "-f" not in command:
                Path(command[-1]).write_bytes(b"Mismatch")
                clock["now"] = 9.5
                return subprocess.CompletedProcess(command, 0, b"", b"")
            if command[0] == "pdftotext":
                page = int(command[command.index("-f") + 1])
                if page == 1:
                    clock["now"] = 11.0
                    return subprocess.CompletedProcess(
                        command, 0, b"Valid fallback text.\n", b""
                    )
            self.fail(f"Unexpected command: {command[0]}")

        run.side_effect = exhaust_deadline

        with self.assertRaises(ExtractionError) as error:
            extract_document(self.pdf_path, self.external_temp, 10)

        self.assertEqual(error.exception.status_code, 504)
        self.assertEqual(
            [
                (call.args[0][0], "-f" in call.args[0])
                for call in run.call_args_list
            ],
            [("pdfinfo", False), ("pdftotext", False), ("pdftotext", True)],
        )
        self.assertFalse((self.external_temp / "poppler-output.txt").exists())

    @patch("extraction.subprocess.run")
    def test_empty_ocr_result_is_kept_and_marked_for_review(
        self, run: unittest.mock.Mock
    ) -> None:
        self.ocr_text = ""
        run.side_effect = self.poppler_and_ocr

        result = extract_document(self.pdf_path, self.external_temp, 30)
        diagnostic = result["page_diagnostics"][1]

        self.assertEqual(diagnostic["method"], "ocr_review")
        self.assertTrue(diagnostic["ocr_applied"])
        self.assertTrue(diagnostic["needs_review"])
        self.assertEqual(diagnostic["ocr_quality"]["label"], "empty")
        self.assertIn("--- PAGE 2 ---", result["text"])
        self.assertEqual(result["summary"]["pages_ocr"], 2)

    @patch("extraction.subprocess.run")
    def test_suspicious_ocr_result_is_kept_and_marked_for_review(
        self, run: unittest.mock.Mock
    ) -> None:
        self.ocr_text = "WUDWDPLHQWR"
        run.side_effect = self.poppler_and_ocr

        result = extract_document(self.pdf_path, self.external_temp, 30)
        diagnostic = result["page_diagnostics"][1]

        self.assertEqual(diagnostic["method"], "ocr_review")
        self.assertTrue(diagnostic["needs_review"])
        self.assertIn("low_vowel_ratio", diagnostic["ocr_quality"]["reasons"])
        self.assertIn("--- PAGE 2 ---\nWUDWDPLHQWR", result["text"])

    @patch("extraction.subprocess.run")
    def test_poppler_failure_is_reported(self, run: unittest.mock.Mock) -> None:
        run.return_value = subprocess.CompletedProcess(
            ["pdfinfo"], 1, b"", b"invalid PDF"
        )

        with self.assertRaises(ExtractionError) as error:
            extract_document(self.pdf_path, self.external_temp, 30)

        self.assertEqual(error.exception.status_code, 422)

    @patch("extraction.subprocess.run")
    def test_tesseract_failure_is_reported(self, run: unittest.mock.Mock) -> None:
        def fail_ocr(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
            if command[0] == "tesseract":
                return subprocess.CompletedProcess(command, 1, b"", b"OCR failure")
            return self.poppler_and_ocr(command, **kwargs)

        run.side_effect = fail_ocr

        with self.assertRaises(ExtractionError) as error:
            extract_document(self.pdf_path, self.external_temp, 30)

        self.assertEqual(error.exception.status_code, 502)
        self.assertFalse((self.external_temp / "page-0002.png").exists())

    @patch("extraction.subprocess.run")
    def test_full_document_pdftotext_failure_is_reported(
        self, run: unittest.mock.Mock
    ) -> None:
        def fail_page(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[bytes]:
            if command[0] == "pdftotext":
                return subprocess.CompletedProcess(command, 1, b"", b"conversion failure")
            return self.poppler_and_ocr(command, **kwargs)

        run.side_effect = fail_page

        with self.assertRaises(ExtractionError) as error:
            extract_document(self.pdf_path, self.external_temp, 30)

        self.assertEqual(error.exception.status_code, 422)

    @patch("extraction.subprocess.run", side_effect=subprocess.TimeoutExpired("pdfinfo", 1))
    def test_process_timeout_is_reported(self, _run: unittest.mock.Mock) -> None:
        with self.assertRaises(ExtractionError) as error:
            extract_document(self.pdf_path, self.external_temp, 30)

        self.assertEqual(error.exception.status_code, 504)


if __name__ == "__main__":
    unittest.main()
