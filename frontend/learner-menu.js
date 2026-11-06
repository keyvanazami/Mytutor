// Who is learning: the name chip at the left of the top bar and its menu
// (board.js wires it). Pure helpers, tested in tests/learner-menu.test.js.
//
// Learners come from GET /api/learners (python_backend/learners.py). The
// pick is remembered per device (localStorage "mytutor.learner") and sent
// as ?learner=<id> on /ws, so practice skips what that learner did before
// and the tutor hears what they have practised. Adding, renaming and
// deleting learners is on the parent page (PIN).

export const LEARNER_KEY = "mytutor.learner";
const VALID_ID = /^[0-9a-f]{8}$/;

// The learner to use: the stored pick if it still exists, else the
// server's default, else the first one; null when there are none.
export function pickLearner(learners, storedId, defaultId) {
  const list = Array.isArray(learners) ? learners : [];
  const has = (id) => list.some((l) => l?.id === id);
  if (storedId && has(storedId)) return storedId;
  if (defaultId && has(defaultId)) return defaultId;
  return list[0]?.id ?? null;
}

export function learnerInitial(name) {
  const ch = String(name ?? "").trim().charAt(0);
  return ch ? ch.toUpperCase() : "?";
}

// What the chip shows: first name only, so it stays small on an iPad.
export function chipName(name) {
  return String(name ?? "").trim().split(/\s+/)[0].slice(0, 16);
}

export function learnerMenuItems(learners, currentId) {
  return (Array.isArray(learners) ? learners : [])
    .filter((l) => VALID_ID.test(String(l?.id ?? "")))
    .map((l) => ({ id: l.id, name: String(l.name ?? ""), initial: learnerInitial(l.name), current: l.id === currentId }));
}

// The ?learner= part of the session URL.
export function learnerQuery(id) {
  return VALID_ID.test(String(id ?? "")) ? `&learner=${id}` : "";
}

// Recent courses are kept per learner on this device.
export function recentCoursesKey(id) {
  return VALID_ID.test(String(id ?? "")) ? `mytutor.recentCourses.${id}` : "mytutor.recentCourses";
}
