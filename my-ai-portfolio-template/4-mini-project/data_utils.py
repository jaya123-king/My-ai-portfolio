"""Data validation and aggregation helpers for the AI-14 project."""
import pandas as pd

REQUIRED_COLUMNS = [
    "appointment_id", "department", "weekday", "time_slot",
    "days_booked_ahead", "sms_sent", "no_show"
]

def validate_appointments(df: pd.DataFrame):
    """Return (is_valid, message). Does not inspect or retain patient details."""
    if df is None or df.empty:
        return False, "The uploaded CSV is empty. Please upload a file with appointment rows."
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        return False, "Missing required columns: " + ", ".join(missing)
    if df["no_show"].isna().any() or df["sms_sent"].isna().any():
        return False, "The no_show and sms_sent columns cannot contain empty values."
    allowed = {"yes", "no"}
    if not set(df["no_show"].astype(str).str.strip().str.lower()).issubset(allowed):
        return False, "The no_show column must contain only Yes or No."
    if not set(df["sms_sent"].astype(str).str.strip().str.lower()).issubset(allowed):
        return False, "The sms_sent column must contain only Yes or No."
    if pd.to_numeric(df["days_booked_ahead"], errors="coerce").isna().any():
        return False, "days_booked_ahead must contain valid numbers."
    return True, "CSV validation successful."

def _rate_table(df: pd.DataFrame, column: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[column, "appointments", "no_shows", "no_show_rate_pct"])
    work = df.copy()
    work["_no_show_flag"] = work["no_show"].astype(str).str.strip().str.lower().eq("yes")
    result = (work.groupby(column, dropna=False)
              .agg(appointments=("appointment_id", "count"),
                   no_shows=("_no_show_flag", "sum"))
              .reset_index())
    result["no_show_rate_pct"] = (result["no_shows"] / result["appointments"] * 100).round(1)
    return result.sort_values("no_show_rate_pct", ascending=False)

def calculate_no_show_rates(df: pd.DataFrame) -> dict:
    """Compute all rates with pandas; the LLM is not used for calculations."""
    valid, message = validate_appointments(df)
    if not valid:
        raise ValueError(message)
    return {
        "weekday": _rate_table(df, "weekday"),
        "time_slot": _rate_table(df, "time_slot"),
        "days_booked_ahead": _rate_table(df, "days_booked_ahead"),
        "sms_sent": _rate_table(df, "sms_sent"),
    }

def overall_metrics(df: pd.DataFrame) -> dict:
    valid, message = validate_appointments(df)
    if not valid:
        raise ValueError(message)
    total = int(len(df))
    no_shows = int(df["no_show"].astype(str).str.strip().str.lower().eq("yes").sum())
    return {"appointments": total, "no_shows": no_shows,
            "no_show_rate_pct": round(no_shows / total * 100, 1) if total else 0.0}

def heatmap_table(df: pd.DataFrame) -> pd.DataFrame:
    """Return weekday x slot no-show percentages, leaving empty combinations as NaN."""
    valid, message = validate_appointments(df)
    if not valid:
        raise ValueError(message)
    work = df.copy()
    work["_no_show_flag"] = work["no_show"].astype(str).str.strip().str.lower().eq("yes")
    grouped = work.groupby(["weekday", "time_slot"]).agg(
        appointments=("appointment_id", "count"),
        no_shows=("_no_show_flag", "sum")
    )
    grouped["rate"] = grouped["no_shows"] / grouped["appointments"] * 100
    return grouped["rate"].unstack("time_slot").round(1)

def build_aggregate_context(df: pd.DataFrame) -> dict:
    """Build a small, aggregate-only payload. Never sends appointment IDs or raw rows."""
    rates = calculate_no_show_rates(df)
    metrics = overall_metrics(df)
    def records(table):
        return table.to_dict(orient="records")
    return {
        "overall": metrics,
        "by_weekday": records(rates["weekday"]),
        "by_time_slot": records(rates["time_slot"]),
        "by_booking_lead_days": records(rates["days_booked_ahead"]),
        "by_sms_status": records(rates["sms_sent"]),
        "weekday_slot_heatmap": heatmap_table(df).where(pd.notna(heatmap_table(df)), None).to_dict(),
    }

def validate_ai_output(data: dict):
    """Validate shape, reminder length, and disallow medical advice/health references."""
    if not isinstance(data, dict):
        return False, "AI response was not a valid structured object."
    if not isinstance(data.get("summary"), str):
        return False, "AI response is missing a text summary."
    reminders = data.get("reminders")
    changes = data.get("operational_changes")
    if not isinstance(reminders, list) or len(reminders) != 3:
        return False, "AI must return exactly three reminder templates."
    if not isinstance(changes, list) or not all(isinstance(x, str) for x in changes):
        return False, "AI operational changes must be a list of text suggestions."
    all_text = " ".join([data["summary"], *reminders, *changes]).lower()
    blocked = ["diagnosis", "diagnose", "treatment", "medicine", "medication",
               "symptom", "disease", "patient condition", "prescription"]
    if any(term in all_text for term in blocked):
        return False, "AI output was blocked because it contained medical advice or health references."
    if not all(isinstance(x, str) and 0 < len(x) <= 160 for x in reminders):
        return False, "Each reminder must be between 1 and 160 characters."
    return True, "AI output validation successful."
