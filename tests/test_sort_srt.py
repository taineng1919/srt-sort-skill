from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = (
    Path(__file__).parents[1] / "skills" / "srt-sort" / "scripts" / "sort_srt.py"
)
spec = importlib.util.spec_from_file_location("sort_srt", MODULE_PATH)
assert spec and spec.loader
sort_srt = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = sort_srt
spec.loader.exec_module(sort_srt)


class SortSrtTests(unittest.TestCase):
    def run_sort(self, content: str, encoding: str = "utf-8") -> tuple[bytes, Path]:
        tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(tempdir.cleanup)
        root = Path(tempdir.name)
        source = root / "input.srt"
        source.write_bytes(content.encode(encoding))
        output = sort_srt.sort_srt(source)
        return output.read_bytes(), output

    def test_sorts_without_changing_timecodes_or_payload(self) -> None:
        source = (
            "2\n00:00:05,000 --> 00:00:06,000\n人工校验。 标点不动！\n\n"
            "1\n00:00:01,000 --> 00:00:02,000\n第一条\n第二行\n"
        )
        raw, _ = self.run_sort(source)
        text = raw.decode("utf-8")
        self.assertEqual(
            text,
            "1\n00:00:01,000 --> 00:00:02,000\n第一条\n第二行\n\n"
            "2\n00:00:05,000 --> 00:00:06,000\n人工校验。 标点不动！\n",
        )

    def test_equal_start_times_keep_original_order(self) -> None:
        source = (
            "9\n00:00:01,000 --> 00:00:02,000\nA\n\n"
            "3\n00:00:01,000 --> 00:00:03,000\nB\n"
        )
        raw, _ = self.run_sort(source)
        text = raw.decode("utf-8")
        self.assertLess(text.index("\nA\n"), text.index("\nB\n"))

    def test_preserves_utf8_bom(self) -> None:
        source = (
            "2\r\n00:00:02,000 --> 00:00:03,000\r\n后\r\n\r\n"
            "1\r\n00:00:01,000 --> 00:00:02,000\r\n前\r\n"
        )
        raw, _ = self.run_sort(source, "utf-8-sig")
        self.assertTrue(raw.startswith(b"\xef\xbb\xbf"))
        text = raw.decode("utf-8-sig")
        self.assertIn("00:00:01,000 --> 00:00:02,000\r\n前", text)
        self.assertIn("00:00:02,000 --> 00:00:03,000\r\n后", text)

    def test_refuses_invalid_block(self) -> None:
        source = "1\nnot a timecode\n不要猜着修\n"
        with tempfile.TemporaryDirectory() as tempdir:
            path = Path(tempdir) / "bad.srt"
            path.write_text(source, encoding="utf-8")
            with self.assertRaises(sort_srt.SrtError):
                sort_srt.sort_srt(path)
            self.assertFalse((Path(tempdir) / "bad.sorted.srt").exists())

    def test_refuses_to_overwrite_input(self) -> None:
        source = "1\n00:00:01,000 --> 00:00:02,000\n正文\n"
        with tempfile.TemporaryDirectory() as tempdir:
            path = Path(tempdir) / "input.srt"
            path.write_text(source, encoding="utf-8")
            with self.assertRaises(sort_srt.SrtError):
                sort_srt.sort_srt(path, path)


if __name__ == "__main__":
    unittest.main()
