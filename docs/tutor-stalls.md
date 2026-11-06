# Tutor stalls after the student speaks

Keyvan (2026-11-06): "there are sometimes pauses where the model is meant
to be thinking but doesn't come back with a response until I speak again."

## What the 2026-11-05 23:53 capture showed

Two different stalls in `data/captures/20261105T235356Z-f295dc.jsonl`:

1. **Promised answer dropped (44 s of silence).** The student asked "What do
   you think?", the tutor called lookAtPaper, the reading was slow, so the
   call was answered with "still reading" and the tutor said "Still looking,
   one moment." Then a newer photo arrived (the mic gate opened on noise, no
   words) and replaced that reading. `PageReading.answer_look` returned
   ("a newer photo's reading takes over") but had already cleared
   `owes_answer`, so the newer reading would only have gone in as a quiet
   note. It then timed out (23 s), and nothing asked the tutor to speak until
   the student said "What happened?".
2. **Gemini Live sat on the turn (18 s).** After "What happened?" the mic gate
   closed and the model sent nothing at all, no words, no tool call, no turn
   end, until the mic opened again 17 s later.

Page readings were also slow that night (10-15 s, two timeouts), which made
both much more likely.

## Fixes (tutor_session.py)

- `answer_look`: when a newer photo takes over a slow lookAtPaper reading,
  the owed answer moves with it (`owes_answer = True`), so the newer
  reading arrives with a request to answer.
- Reply watch (`TutorSession.reply_watch`, `SessionState.reply_overdue`):
  after the mic gate closes, if the student's words were heard and the model
  sent nothing back for `REPLY_WAIT` seconds (default 5), the tutor gets
  `REPLY_NUDGE_TEXT` once as a turn to answer. Words arriving up to
  `REPLY_WATCH_LIMIT` (20 s) after the gate closed still count, since
  transcriptions can trail the audio. Any model output (audio, words, tool
  call, turn end) counts as a reaction. Debug shows "no reply after N s,
  asked the tutor to answer" and the capture gets a `reply_nudge` event.
  `REPLY_WAIT=0` turns it off.

If readings stay slow, try `GEMINI_PAPER_MODEL=gemini-flash-lite-latest`.
