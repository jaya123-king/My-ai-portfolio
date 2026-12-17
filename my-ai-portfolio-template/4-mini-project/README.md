# Clinic Appointment No-Show Analyzer (AI-14)

A Streamlit mini-project that analyzes clinic appointment attendance patterns, calculates no-show rates with Pandas, displays a weekday × time-slot heatmap, and uses the Groq API to summarize aggregate patterns and draft three short reminder messages.

## 1. Problem statement
Clinic administrators need a simple way to identify appointment time patterns associated with missed appointments and prepare friendly reminders. This project analyzes non-identifying appointment data and provides operational insights.

## 2. Dataset and source
- File: `appointments.csv` (also available at `data/appointments.csv`)
- Included dataset: 180 synthetic rows created for this assignment.
- Required columns: `appointment_id`, `department`, `weekday`, `time_slot`, `days_booked_ahead`, `sms_sent`, `no_show`.
- You may replace it with a public dataset, but keep the required columns and use only synthetic or properly anonymized records.

## 3. Features
- CSV upload, validation, and preview.
- No-show rates by weekday, time slot, booking lead time, and SMS status.
- Weekday × time-slot heatmap.
- Groq-generated plain-language summary.
- Exactly three reminder templates, each validated against the 160-character limit.
- Operational suggestions based on aggregate figures.

## 4. AI workflow and prompts
1. Pandas validates the dataset and calculates all counts, totals, averages, and rates.
2. `data_utils.py` creates an aggregate-only context; appointment IDs and raw rows are not sent to the LLM.
3. `app.py` sends aggregate statistics to Groq.
4. The model returns JSON containing a summary, three reminders, and operational suggestions.
5. The application validates the output, rejects medical/health references, and checks each reminder length.
6. Prompt documentation is in the `prompts/` folder.

## 5. Model used
Default model: `llama-3.3-70b-versatile` through the Groq API. You can change it with the `GROQ_MODEL` environment variable if the model is available to your Groq account.

## 6. Installation and local run

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd AI-14-Clinic-No-Show-Analyzer

python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

Install packages:
```bash
pip install -r requirements.txt
```

Create a `.env` file by copying `.env.example`, then add your own Groq API key:
```env
GROQ_API_KEY=your_actual_key
GROQ_MODEL=llama-3.3-70b-versatile
```

Do not commit `.env` or share your API key.

Run:
```bash
streamlit run app.py
```

The app can display the included synthetic sample data without an upload. Upload a CSV to analyze another dataset.

## 7. Testing
Run:
```bash
pytest -v
```
Test cases and result recording template are in `test-results/test-log.md`. Update actual results only after running the tests.

## 8. Deployment (Streamlit Community Cloud)
1. Push the project to GitHub.
2. Create a new app in Streamlit Community Cloud and select `app.py`.
3. In the app settings, add `GROQ_API_KEY` under Secrets. Optionally add `GROQ_MODEL`.
4. Deploy and test with the included sample CSV.
5. Add your real deployed URL here: **Live app link:** _Add after deployment._

## 9. Responsible AI and limitations
- The app must not give medical advice or refer to any patient's health condition.
- Use synthetic data only for this assignment; do not upload real patient records or confidential information.
- Only aggregated, non-identifying appointment statistics are sent to the LLM.
- Pandas, not the LLM, calculates all statistics.
- Patterns are associations, not proof of causes.
- AI-generated summaries and suggestions may be inaccurate and must be reviewed.
- API errors, invalid JSON, and unsafe output are handled with clear UI messages.

## 10. Improvement and re-test
The prompt requires a fixed JSON structure, exactly three SMS templates under 160 characters, and non-medical operational analysis. Re-run the test cases after prompt changes and document the observed result honestly.

## 11. Repository contents
- `app.py` — Streamlit UI and Groq API call
- `data_utils.py` — validation and Pandas calculations
- `appointments.csv`, `data/appointments.csv` — synthetic sample data
- `prompts/` — prompt documentation
- `test_data_utils.py` — automated tests
- `test-results/` — test log and report
- `.env.example`, `.gitignore`, `requirements.txt` — configuration and dependencies
