# Part A Discovery Note: Assignments and Submissions

## Confirmed by the user

- The assignments screen is a card/list view.
- Each card shows course code and name, assignment name, total marks, start date,
  end/deadline date, days left or an expired label, brief availability, submission
  status, and a submit/upload action.
- A notice warns students that missing the deadline closes submission.
- The original university portal branding and wording must not be copied.
- Only PDF files can be submitted.
- PDF content must be detected independently of the filename and client MIME type.
- Uploaded PDFs must be parsed, and encrypted, corrupt/truncated, JavaScript,
  launch-action, or embedded-file PDFs must be rejected.
- The upload limit is tenant-configurable with a default of 10 MB.
- There is no late submission.
- The submission is closed after the deadline.
- An unsubmitted assignment after the deadline is labelled "Expired".
- Before the deadline, a student can delete and re-upload as often as needed.
- After the deadline, neither delete nor upload is allowed.
- A graded submission cannot be deleted.
- Upload and delete operations create audit log entries.
- Hard delete is used for the submitted file and submission row.
- Deadline checks use a backend-controlled injectable clock.
- At the exact deadline, submission is closed.
- One second before the deadline remains open.

## Assumed

- How obtained marks and feedback are presented after grading.
- Whether a student can download a previously submitted PDF.

These two behaviors will not be implemented until the user confirms them.
*** Update File: C:\Users\H_KhaN\OneDrive\Desktop\saas_cms_management_system\DECISIONS.md
