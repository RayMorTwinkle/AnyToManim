"""Regression cases for clock selection and bilingual cue allocation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from anytomanim import subs


class CaptionClockTests(unittest.TestCase):
    def test_bad_audit_uses_matching_reference(self):
        beat = {"id": "b01", "narration": "看", "audio_seconds": 2}
        good = {"beat": "b01", "start": 15, "audio_seconds": 2}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref = root / "render.srt"
            ref.write_text("1\n00:00:04,000 --> 00:00:06,000\n看\n")
            audit = root / "render.audit.json"
            for data in ('{', {"partial": True, "beats": [good]},
                         {"beats": [dict(good, status="failed")]},
                         {"beats": [good, good]}, {"beats": [None]},
                         {"beats": [dict(good, start=-1)]},
                         {"beats": [dict(good, audio_seconds=0)]}):
                with self.subTest(data=data):
                    audit.write_text(data if isinstance(data, str) else json.dumps(data))
                    self.assertEqual(subs.beat_timings([beat], ref, audit=audit),
                                     ([(4, 6)], "ref-srt"))

    def test_clock_rejects_backwards_or_submillisecond_windows(self):
        beats = [{"id": "b01", "narration": "看", "audio_seconds": 2}]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref = root / "render.srt"
            ref.write_text("1\n00:00:04,000 --> 00:00:03,000\n看\n")
            audit = root / "audit.json"
            audit.write_text(json.dumps({"beats": [
                {"beat": "b01", "start": 1, "audio_seconds": 0.0002}]}))
            self.assertEqual(subs.beat_timings(beats, ref, audit=audit),
                             ([(0, 2)], "estimate"))

    def test_reference_file_order_must_follow_the_narration(self):
        beats = [{"id": "b01", "narration": "看", "audio_seconds": 2},
                 {"id": "b02", "narration": "听", "audio_seconds": 1}]
        with TemporaryDirectory() as tmp:
            ref = Path(tmp) / "render.srt"
            ref.write_text("1\n00:00:04,000 --> 00:00:06,000\n看\n\n"
                           "2\n00:00:01,000 --> 00:00:02,000\n听\n")
            self.assertEqual(subs.beat_timings(beats, ref, gap=1),
                             ([(0, 2), (3, 4)], "estimate"))

    def test_indivisible_translation_stays_visible_for_each_cjk_cue(self):
        line = "波形显示持续变化的画面与每一段旁白的起点和终点。" * 3
        manifest = {"language": "zh", "beats": [
            {"id": "b01", "narration": line, "audio_seconds": 1.013,
             "subtitle": {"en": "A", "zh": line}}]}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "beats.json"
            path.write_text(json.dumps(manifest))
            subs.generate(path, root)
            cues = subs._parse_ref_srt(root / "beats.bilingual.srt")
            self.assertGreater(len(cues), 1)
            self.assertTrue(all(b > a for a, b, _ in cues))
            self.assertEqual(cues[0][0], 0)
            self.assertEqual(cues[-1][1], 1.013)
            self.assertEqual([b for a, b, _ in cues[:-1]], [a for a, b, _ in cues[1:]])
            self.assertTrue(all(s.splitlines()[0] == "A" for _, _, s in cues))
            self.assertEqual("".join(s.splitlines()[1] for _, _, s in cues), line)

    def test_whitespace_translation_is_omitted_from_shared_cues(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "beats.json"
            path.write_text(json.dumps({"language": "zh", "beats": [{
                "id": "b01", "narration": "看", "audio_seconds": 1,
                "subtitle": {"en": "  " * 100, "zh": "看"}}]}))
            subs.generate(path, root)
            self.assertEqual(subs._parse_ref_srt(root / "beats.bilingual.srt"),
                             [(0, 1, "看")])

    def test_impossible_cue_budget_preserves_prior_exports(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "beats.json"
            path.write_text(json.dumps({"language": "zh", "beats": [{
                "id": "b01", "narration": "数", "audio_seconds": 0.001,
                "subtitle": {"en": "A", "zh": "数" * 56}}]}))
            existing = root / "beats.en.srt"
            existing.write_text("last good output")
            with self.assertRaisesRegex(ValueError, "millisecond"):
                subs.generate(path, root)
            self.assertEqual(existing.read_text(), "last good output")
            self.assertFalse((root / "beats.zh.srt").exists())
