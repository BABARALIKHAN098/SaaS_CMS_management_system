# Part C Discovery Note — Fees and Accounts Ledger

## Confirmed

- The reference ledger is a simple list of account entries.
- The student sees a current balance, recent entry date, and a newest-first ledger with date filters and pagination.
- Store PKR in integer minor units. Debits increase the debt, credits reduce it, and any opening balance is a ledger entry.
- The ledger is read-only for students. The release scope excludes payment and document generation.

## Taken from screenshots

The handover conveys the ledger concept through the user's description.

## Assumed

The approved Part C plan uses the entry date followed by entry ID for stable ordering when dates are equal. The API computes each running balance across the full ledger before filtering or pagination.
