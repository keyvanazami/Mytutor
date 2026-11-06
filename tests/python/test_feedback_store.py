import base64
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from python_backend.feedback_store import feedback_file, is_valid_feedback_id, list_feedback, save_feedback

JPEG = base64.b64encode(b"\xff\xd8\xff\xe0fake-jpeg").decode()


class FeedbackStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_saves_record_and_images(self):
        doc = save_feedback(
            {"pane": "page", "note": "upside down", "course": "AP Physics 1"},
            {"screenshot": JPEG, "camera": "data:image/jpeg;base64," + JPEG, "pane": "not base64!", "evil": JPEG},
            server={"liveModel": "m"},
            directory=self.dir,
            now=datetime(2026, 11, 6, 3, 0, tzinfo=timezone.utc),
        )
        self.assertTrue(is_valid_feedback_id(doc["id"]))
        self.assertTrue(doc["id"].startswith("20261106T030000Z-"))
        self.assertEqual(doc["images"], {"screenshot": "screenshot.jpg", "camera": "camera.jpg"})
        self.assertEqual(sorted(doc["imagesSkipped"]), ["evil", "pane"])
        out = self.dir / doc["id"]
        self.assertEqual((out / "camera.jpg").read_bytes()[:2], b"\xff\xd8")
        saved = json.loads((out / "feedback.json").read_text())
        self.assertEqual(saved["note"], "upside down")
        self.assertEqual(saved["server"], {"liveModel": "m"})
        self.assertEqual(saved["schema"], "mytutor.feedback/v1")

    def test_list_and_file_lookup(self):
        a = save_feedback({"pane": "board", "note": "a"}, {}, directory=self.dir,
                          now=datetime(2026, 11, 6, 1, 0, tzinfo=timezone.utc))
        b = save_feedback({"pane": "board", "note": "b"}, {"screenshot": JPEG}, directory=self.dir,
                          now=datetime(2026, 11, 6, 2, 0, tzinfo=timezone.utc))
        items = list_feedback(self.dir)
        self.assertEqual([i["id"] for i in items], [b["id"], a["id"]])
        self.assertIsNotNone(feedback_file(b["id"], "screenshot.jpg", self.dir))
        self.assertIsNone(feedback_file(a["id"], "screenshot.jpg", self.dir))
        self.assertIsNone(feedback_file(b["id"], "../x", self.dir))
        self.assertIsNone(feedback_file("../../etc", "feedback.json", self.dir))

    def test_rejects_non_object(self):
        with self.assertRaises(ValueError):
            save_feedback(["x"], directory=self.dir)


if __name__ == "__main__":
    unittest.main()
