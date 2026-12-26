# Faculty attendance

No university faculty screens were available. The following assumptions follow common practice and the accepted implementation plan.

- Confirmed — If the teacher fails to take attendance, mark every eligible student in that class absent automatically.
- Assumed — Track each meeting independently, including two on the same day.
- Assumed — Assigned primary and assistant instructors can mark and correct. On-leave staff can only read. Departed staff cannot sign in.
- Assumed — Marking opens at class start. The automatic deadline is 24 hours after class end. Allow 24 hours after first submission or automatic marking to correct. Corrections do not extend this deadline.
- Assumed — Use the enrollment interval at class start. Skip cancellations, holidays, pre-activation history and uncertain historical withdrawals. Classes follow the tenant calendar and local clock.
- Assumed — Start with unmarked students. Remarks are student-visible and limited to 500 characters. Reject stale edits.
- Assumed — Average the non-null percentages of enrolled students. Count completed roll calls, including automatic ones, as held.
