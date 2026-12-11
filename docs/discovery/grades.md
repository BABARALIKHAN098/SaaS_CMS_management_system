# Part B Discovery Note — Grade Book and Results

## Taken from screenshots

The Spec 09 handover describes the Grade Book screenshot as showing:

- CGPA including failed courses and CGPA excluding failed courses.
- Highest classmate CGPA, the student's CGPA, and counts ahead and behind.
- Term GPA boxes ordered newest first, followed by GPA by semester number.

## Confirmed

- Part B is read-only for students. Build on the merged design system with fictional demo data.
- Resolve tenant and student identity from the verified session. A foreign enrollment returns 404.
- Add every new route to the isolation suite and write isolation tests before endpoint code.

## Assumed and awaiting approval

- Build a current-term course summary, course assessment detail, and historical results page at `/grades`, `/grades/[id]`, and `/results`, using the proposed API routes and tables. Show category, assessment name, marks earned, maximum marks, and weight in the detail view. Defer the transcript unless requested.
- Calculate each GPA and CGPA using course grade points weighted by credit hours. Use a tenant-configured grade scale. Use full precision for calculations and round displayed values to two decimals, half up. Confirm each grade band's minimum percentage, letter, grade points and pass/fail status, and any intermediate rounding rule.
- Use only published marks and results, omit dropped enrollments, and display missing aggregates as a dash. Exclude failed attempts from both numerator and denominator in the excluding-failures CGPA. Count each eligible repeat attempt unless an approved replacement rule applies.
- Use completed academic terms for historical results. Confirm what makes a term complete and how academic terms map to a student's semester number, including repeated or summer terms.
- Compare students in the same tenant, program, and selected term. Use CGPA including failures, count equal CGPAs as ties, exclude the requesting student from peer counts, and suppress the peer comparison below the tenant-configured cohort minimum. Confirm the reference term, the minimum and whether the requesting student counts toward it, and whether ties use full or displayed precision.
- Seed assignment assessment marks independently for Part B. Confirm whether published grades should instead integrate with Part A and whether assignment marks or feedback need a separate display.

## Repository findings

- Spec 08 is present on local main via PR #6 at `bf9fb23`. The live remote is checked before branching.
- Part A stores PDF bytes in the database and serves assignment briefs to enrolled students. It has a graded submission status but no earned-marks field or student submission download. Confirm whether submission downloads need a separate follow-up.

## Approved defaults

- The demo uses a tenant-configured 4.0 scale with fictional grade bands. Each result keeps the grade points and pass or fail classification used when it was published.
- Comparison uses the most recent completed term represented in the student's enrollment history, a default minimum of five ranked students including the requester, and unrounded scores for ahead and behind counts.
- Semester numbers are seeded explicitly. Assignment assessments are seeded independently. Transcripts and submission downloads are deferred.
