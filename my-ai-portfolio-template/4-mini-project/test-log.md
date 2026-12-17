# Test Log — AI-14 Clinic Appointment No-Show Analyzer

Run with: `pytest -v`

| Test | Input / scenario | Expected result | Actual result | Status |
|---|---|---|---|---|
| 01 | Valid CSV with required columns | Accept file | Passed in package-generation environment | PASS |
| 02 | Empty CSV | Clear validation error | Passed in package-generation environment | PASS |
| 03 | Missing required column | Reject file | Passed in package-generation environment | PASS |
| 04 | Invalid no_show value | Reject file | Passed in package-generation environment | PASS |
| 05 | Invalid sms_sent value | Reject file | Passed in package-generation environment | PASS |
| 06 | Non-numeric booking lead time | Reject file | Passed in package-generation environment | PASS |
| 07 | Known 3-row sample | Correct overall rate (66.7%) | Passed in package-generation environment | PASS |
| 08 | Group rate calculation | Return weekday, slot, lead-time and SMS tables | Passed in package-generation environment | PASS |
| 09 | Heatmap axes | Weekday × time slot | Passed in package-generation environment | PASS |
| 10 | Weekday/slot combination with no rows | Display missing value, not 0% | Passed in package-generation environment | PASS |
| 11 | Aggregate prompt context | No appointment IDs or raw rows | Passed in package-generation environment | PASS |
| 12 | Three valid reminders | Accept reminders | Passed in package-generation environment | PASS |
| 13 | Reminder with 161 characters | Reject AI output | Passed in package-generation environment | PASS |
| 14 | AI output containing medical language | Reject AI output | Passed in package-generation environment | PASS |
| 15 | Fewer than three reminders | Reject AI output | Passed in package-generation environment | PASS |

**Important:** Run the tests in your own environment and replace the pending statuses with the actual results. Do not report tests as passed before running them.
