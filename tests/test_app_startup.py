from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QLocale, QSettings

from lucidfocus.app import _initial_language


class StartupTests(unittest.TestCase):
    def test_first_run_language_is_valid(self) -> None:
        """Regression: Qt 6 has no QLocale.Taiwanese attribute."""
        with tempfile.TemporaryDirectory() as td:
            settings = QSettings(str(Path(td) / "settings.ini"), QSettings.IniFormat)
            settings.clear()
            language = _initial_language(settings)
            self.assertIn(language, {"zh", "en"})
            if QLocale.system().name().lower().startswith("zh"):
                self.assertEqual(language, "zh")
            else:
                self.assertEqual(language, "en")

    def test_saved_language_wins(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            settings = QSettings(str(Path(td) / "settings.ini"), QSettings.IniFormat)
            settings.setValue("language", "en")
            self.assertEqual(_initial_language(settings), "en")
            settings.setValue("language", "zh")
            self.assertEqual(_initial_language(settings), "zh")


if __name__ == "__main__":
    unittest.main()
