"""SessionState and the session events (python_backend/tutor_session.py).
The full relay is exercised through /ws in test_paper_reader.py,
test_animation_prebuild.py and test_capture_replay.py."""
from __future__ import annotations

import unittest
from types import SimpleNamespace

from python_backend.tutor_mode import BOARD_REMINDER, BOARD_REMINDER_TURNS
from python_backend.tutor_session import (
    ALREADY_ANSWERED_WORDS,
    ASKED_JUST_BEFORE,
    PrebuildOnReading,
    SessionListener,
    SessionState,
    TutorSession,
)


class SessionStateTest(unittest.TestCase):
    def test_starts_idle_and_quiet(self):
        s = SessionState()
        self.assertTrue(s.tutor_idle.is_set())
        self.assertFalse(s.student_talking)
        self.assertFalse(s.owes_answer)
        self.assertIsNone(s.look_page)

    def test_words_during_a_reading_mean_an_answer_is_owed(self):
        s = SessionState()
        s.heard_student(10.0, reading_busy=False)
        self.assertFalse(s.owes_answer)
        s.heard_student(11.0, reading_busy=True)
        self.assertTrue(s.owes_answer)
        self.assertTrue(s.asked_just_before(11.0 + ASKED_JUST_BEFORE - 0.1))
        self.assertFalse(s.asked_just_before(11.0 + ASKED_JUST_BEFORE + 0.1))

    def test_no_answer_wanted_once_the_tutor_answered_or_mid_sentence(self):
        s = SessionState()
        self.assertTrue(s.answer_still_wanted())
        s.tutor_said("let me take a close look")
        self.assertTrue(s.answer_still_wanted())
        s.tutor_said(" ".join(["word"] * ALREADY_ANSWERED_WORDS))
        self.assertFalse(s.answer_still_wanted())
        s.heard_student(1.0, reading_busy=False)  # resets the count
        s.student_talking = True
        self.assertFalse(s.answer_still_wanted())  # would talk over them
        s.tutor_speaking()
        self.assertTrue(s.answer_still_wanted())

    def test_board_reminder_after_plain_turns(self):
        s = SessionState()
        for _ in range(BOARD_REMINDER_TURNS - 1):
            s.turn_complete()
        self.assertEqual(s.take_board_reminder(), "")
        s.turn_complete()
        self.assertTrue(s.take_board_reminder().endswith(BOARD_REMINDER))
        self.assertEqual(s.take_board_reminder(), "")  # taken
        for _ in range(BOARD_REMINDER_TURNS):
            s.turn_complete()
        s.board_used()
        self.assertEqual(s.take_board_reminder(), "")


class EventsTest(unittest.TestCase):
    def session(self) -> TutorSession:
        return TutorSession(mode="tutor", client_ws=None, send=None)

    def test_model_messages_drive_the_state_and_events(self):
        events = []

        class Spy(SessionListener):
            def tutor_turn_ended(self):
                events.append("turn ended")

        relay = self.session()
        relay.listeners.append(Spy())
        relay.on_model_message({"toolCall": {"functionCalls": [{"name": "showOnBoard"}]}})
        relay.on_model_message({"serverContent": {"outputTranscription": {"text": "one two"}}})
        self.assertFalse(relay.state.tutor_idle.is_set())
        self.assertEqual(relay.state.tutor_words_since_heard, 2)
        relay.on_model_message({"serverContent": {"turnComplete": True}})
        relay.on_model_message({"serverContent": {"interrupted": True}})
        self.assertTrue(relay.state.tutor_idle.is_set())
        self.assertEqual(relay.state.turns_since_board, 1)  # interruptions don't count
        self.assertEqual(events, ["turn ended", "turn ended"])

    def test_prebuilder_hears_each_reading(self):
        seen = []
        relay = self.session()
        relay.listeners.append(PrebuildOnReading(SimpleNamespace(see_page=seen.append)))
        relay.emit("reading_landed", "2x = 5")
        self.assertEqual(seen, ["2x = 5"])


if __name__ == "__main__":
    unittest.main()
