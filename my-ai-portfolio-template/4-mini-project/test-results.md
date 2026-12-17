# Test Results — Clinic Appointment No-Show Analyzer

## Project information
- Assignment: AI-14
- Project: Clinic Appointment No-Show Analyzer
- Stack: Streamlit, Groq API, Pandas
- Dataset: Synthetic appointment data (180 rows)

## Testing objectives
1. Validate CSV structure and values.
2. Verify pandas-based no-show calculations.
3. Check weekday × time-slot heatmap behavior.
4. Ensure the AI receives aggregate statistics only.
5. Enforce exactly three SMS reminders, each no longer than 160 characters.
6. Reject AI output containing medical advice or health references.

## Test cases
See [test-log.md](test-log.md) for 15 test cases and the actual-result column.

## AI analysis and limitations
The AI is used only to summarize aggregated appointment patterns and draft reminder text. It does not calculate counts or rates. Observed associations do not establish causes. AI output can be incomplete or incorrect, so the application validates the response and displays errors when validation fails.

## Prompt improvement and re-test
The prompt was tightened to request JSON with fixed keys, exactly three SMS reminders, a strict 160-character limit, and no medical advice. Re-run the app and test log after any prompt change; record whether the change improves output.

## Responsible AI checks
- Synthetic data is supplied by default.
- No patient names, contact details, or health data are included.
- Only aggregate statistics are sent to Groq.
- Medical/health-related AI output is rejected.
- API key is read from environment variables or Streamlit Secrets, not source code.


## Automated test execution
Executed in the package-generation environment: `[32m[32m[1m15 passed[0m[32m in 0.13s[0m[0m`.
