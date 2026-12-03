import unittest
from unittest import mock

from python_backend import agent


class PickLiveModelTest(unittest.TestCase):
    def test_default_unless_previous_asked(self):
        with mock.patch.object(agent, "DEFAULT_LIVE_MODEL", "new-live"), mock.patch.object(
            agent, "PREVIOUS_LIVE_MODEL", "old-live"
        ):
            self.assertEqual(agent.pick_live_model(None), "new-live")
            self.assertEqual(agent.pick_live_model(""), "new-live")
            self.assertEqual(agent.pick_live_model("previous"), "old-live")
            # Only the two configured models can be picked.
            self.assertEqual(agent.pick_live_model("gemini-anything"), "new-live")

    def test_no_previous_model_configured(self):
        with mock.patch.object(agent, "DEFAULT_LIVE_MODEL", "new-live"), mock.patch.object(
            agent, "PREVIOUS_LIVE_MODEL", ""
        ):
            self.assertEqual(agent.pick_live_model("previous"), "new-live")


if __name__ == "__main__":
    unittest.main()
