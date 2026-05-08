// Tiny pure helper extracted so node:test can import it without the rest of
// app.js (which depends on browser globals like `document` and absolute-path
// module specifiers that only the static-served browser context resolves).
//
// Two URL builders:
//   - visualUrlForIndex(i):              static lesson, served from /visuals/
//   - visualUrlForLessonIndex(id, i):    dynamic lesson, served from
//                                        /lessons/<id>/visuals/

function zeroPad2(i) {
  if (typeof i !== "number" || !Number.isInteger(i) || i < 0) {
    throw new RangeError(`expected non-negative integer, got ${i}`);
  }
  return String(i).padStart(2, "0");
}

export function visualUrlForIndex(i) {
  return `visuals/paragraph-${zeroPad2(i)}.js`;
}

export function visualUrlForLessonIndex(lessonId, i) {
  if (typeof lessonId !== "string" || !lessonId) {
    throw new TypeError("visualUrlForLessonIndex: lessonId must be a non-empty string");
  }
  return `lessons/${encodeURIComponent(lessonId)}/visuals/paragraph-${zeroPad2(i)}.js`;
}
