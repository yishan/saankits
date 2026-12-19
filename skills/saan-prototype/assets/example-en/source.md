# Device Borrowing | Requirements Specification (Example)

Fictional material used only to demonstrate how `saan-prototype` works.

## Functional requirements

| ID | Condition | Handling | Feedback |
|---|---|---|---|
| FR-B01 | An employee borrows a device with status "Available" | Device becomes "Borrowed" with the current employee as holder | Show borrow success message [Proposal] |
| FR-B02 | Device is already "Borrowed" | Reject the borrow request; device stays unchanged | Show device already borrowed message [Proposal] |
| FR-R01 | The current holder returns a device they borrowed | Device becomes "Available" | — |

The entry label "Devices" and the states "Available" and "Borrowed" are confirmed; all other wording is proposed.

## Acceptance scenarios

| ID | Rule | Precondition | Action | Expected result |
|---|---|---|---|---|
| AC-01 | FR-B01 | Projector is available | Employee A borrows the projector | Projector is Borrowed, held by Employee A |
| AC-02 | FR-B02 | Projector is already borrowed by Employee B | Employee A tries to borrow the projector | Borrow fails; projector stays unchanged |
| AC-03 | FR-R01 | Employee A borrowed the projector | Employee A returns it | Projector is Available |

## Open questions

| ID | Question | Impact |
|---|---|---|
| Q-01 | How long is the borrowing period, and how should overdue devices be handled? | Borrow form, reminders |
| Q-02 | Can an administrator return a device on an employee's behalf? | Return permissions |
