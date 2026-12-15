"""
Offline tests for the Language Translation Tool.

No network is used: the API function is mocked / forced offline.

Run from the project root:
    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import app  # noqa: E402


class TestLanguageValidation(unittest.TestCase):
    def test_all_required_languages_supported(self):
        for code in ["en", "hi", "es", "fr", "de", "ja", "ur", "bn", "ta", "te"]:
            self.assertEqual(app.validate_language(code), code)

    def test_language_code_is_case_insensitive(self):
        self.assertEqual(app.validate_language("HI"), "hi")
        self.assertEqual(app.validate_language(" En "), "en")

    def test_unsupported_language_rejected(self):
        with self.assertRaises(ValueError):
            app.validate_language("xx")
        with self.assertRaises(ValueError):
            app.validate_language("")

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            app.translate("   ", "en", "hi", force_offline=True)

    def test_same_source_and_target_rejected(self):
        with self.assertRaises(ValueError):
            app.translate("Hello", "en", "en", force_offline=True)

    def test_too_long_text_rejected(self):
        with self.assertRaises(ValueError):
            app.translate("a" * 501, "en", "hi", force_offline=True)


class TestPhrasebookFallback(unittest.TestCase):
    def test_hello_english_to_hindi(self):
        self.assertEqual(app.phrasebook_translate("Hello", "en", "hi"), "नमस्ते")

    def test_punctuation_and_case_ignored(self):
        self.assertEqual(
            app.phrasebook_translate("  THANK YOU! ", "en", "es"), "Gracias"
        )

    def test_reverse_direction_via_pivot(self):
        # Hindi -> Spanish works through the English pivot entry.
        self.assertEqual(app.phrasebook_translate("नमस्ते", "hi", "es"), "Hola")

    def test_every_language_pair_for_hello(self):
        for source in app.LANGUAGES:
            for target in app.LANGUAGES:
                if source == target:
                    continue
                source_text = app.PHRASEBOOK["hello"][source]
                result = app.phrasebook_translate(source_text, source, target)
                self.assertEqual(result, app.PHRASEBOOK["hello"][target])

    def test_unknown_phrase_returns_none(self):
        self.assertIsNone(
            app.phrasebook_translate("quantum entanglement lecture", "en", "hi")
        )


class TestTranslateFlow(unittest.TestCase):
    def test_force_offline_labels_source(self):
        result = app.translate("Hello", "en", "hi", force_offline=True)
        self.assertEqual(result["translated"], "नमस्ते")
        self.assertIn("Offline phrasebook", result["source_label"])

    def test_api_success_labels_source(self):
        result = app.translate(
            "Good day", "en", "fr",
            api_fn=lambda text, source, target: "Bonne journée",
        )
        self.assertEqual(result["translated"], "Bonne journée")
        self.assertEqual(result["source_label"], "MyMemory API")

    def test_api_failure_falls_back_to_phrasebook(self):
        def broken_api(text, source, target):
            raise RuntimeError("network down")

        result = app.translate("Thank you", "en", "ja", api_fn=broken_api)
        self.assertEqual(result["translated"], "ありがとう")
        self.assertIn("Offline phrasebook", result["source_label"])

    def test_api_failure_and_unknown_phrase_raises(self):
        def broken_api(text, source, target):
            raise RuntimeError("network down")

        with self.assertRaises(RuntimeError):
            app.translate("some unknown sentence here", "en", "hi",
                          api_fn=broken_api)


if __name__ == "__main__":
    unittest.main()
