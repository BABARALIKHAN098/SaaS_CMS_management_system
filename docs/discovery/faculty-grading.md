# Faculty assignments and grading

These workflows follow common university practice. No live university screens were available.

## Confirmed by Spec 12

- Faculty see only their own offerings. Faculty on leave can read only. Rosters show registration numbers and names without contact information.
- Drafts stay private. Publication makes work available at the start time. Only enrolled students submit one validated PDF within the configured 10–20 MB limit. The server deadline ends submissions. Graded work cannot be deleted.
- Assignment and grade publication are separate. Faculty explicitly confirm partial publication when submissions are still ungraded. Unpublished marks and feedback stay private.
- Assessments cannot exceed 100% combined weight. Every enrolled student needs a mark or explicit absence before assessment publication. Audit all changes without feedback or filenames.

## Confirmed by the user during implementation

- Assigned assistants have the same grading and publishing permissions as primary instructors.
- PDF review and grading begin at the deadline. Manual closure after the deadline keeps assignments in student history.
- Use two decimal places. Require reasons for published grade corrections.
- Missing submissions remain unmarked. An explicit absence stores a null mark, displays a dash and contributes zero without redistributing weight.
- Synchronize linked marks and publication. Release final results only with complete published assessments totaling 100%.

## Assumed

- One assignment links to one assessment of the same offering and total. A linked assessment accepts marks through its assignment, with explicit absence for non-submitters. Incomplete linked work must satisfy assessment completeness before coordinated publication.
- Faculty resolve concurrent edits by reloading current values.
- Reuse a student's recorded semester within a term. Otherwise increment the most recent prior semester, starting at 1 for students without earlier results.
