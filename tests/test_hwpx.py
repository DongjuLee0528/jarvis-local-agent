import tempfile
import unittest
from pathlib import Path

from jarvis_hwpx import replace_hwpx_text


class HwpxTest(unittest.TestCase):
    def test_replaces_once_without_changing_original(self):
        from jakal_hwpx import HwpxDocument

        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root)
            original = workspace / "source.hwpx"
            document = HwpxDocument.blank()
            document.append_paragraph("Before-947")
            document.save(original)
            original_bytes = original.read_bytes()

            result = replace_hwpx_text(workspace, "source.hwpx", "edited.hwpx", "Before-947", "After-283")
            self.assertEqual(result["replacements"], 1)
            self.assertEqual(original.read_bytes(), original_bytes)
            self.assertIn("After-283", HwpxDocument.open(workspace / "edited.hwpx").get_document_text())
            with self.assertRaises(FileExistsError):
                replace_hwpx_text(workspace, "source.hwpx", "edited.hwpx", "Before-947", "Again-112")

    def test_rejects_unsafe_or_ambiguous_edits(self):
        from jakal_hwpx import HwpxDocument

        with tempfile.TemporaryDirectory() as root:
            workspace = Path(root)
            document = HwpxDocument.blank()
            document.append_paragraph("Repeat Repeat")
            document.save(workspace / "source.hwpx")
            (workspace / "linked.hwpx").symlink_to(workspace / "source.hwpx")
            for source, output, old in (
                ("../source.hwpx", "edited.hwpx", "Repeat"),
                ("linked.hwpx", "edited.hwpx", "Repeat"),
                ("source.hwpx", "../edited.hwpx", "Repeat"),
                ("source.hwpx", "edited.hwpx", "Repeat"),
            ):
                with self.subTest(source=source, output=output), self.assertRaises((ValueError, OSError)):
                    replace_hwpx_text(workspace, source, output, old, "Changed")
            self.assertFalse((workspace / "edited.hwpx").exists())


if __name__ == "__main__":
    unittest.main()
