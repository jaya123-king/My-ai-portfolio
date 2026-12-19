"""Pure pandas + validation logic. No LLM calls and no Streamlit here,
so every number shown or sent to the AI is computed by pandas."""
import json
import re

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ["appointment_id", "department", "weekday", "time_slot",
                    "days_booked_ahead", "sms_sent", "no_show"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SLOTS = ["Morning", "Afternoon", "Evening"]
LEAD_BINS = [-1, 3, 7, 14, 30, np.inf]
LEAD_LABELS = ["0-3 days", "4-7 days", "8-14 days", "15-30 days", "31+ days"]
MIN_SAMPLE = 5      # groups smaller than this are flagged LOW_SAMPLE
SMS_LIMIT = 160

_DAY_MAP = {d[:3].lower(): d for d in WEEKDAYS}
_SLOT_MAP = {s.lower(): s for s in SLOTS}
_YN_MAP = {"yes": "Yes", "no": "No"}

MEDICAL_PATTERN = re.compile(
    r"\b(diagnos\w*|treat(?:ment|ments|ed|ing)?|therap\w*|symptom\w*|disease\w*|"
    r"illness\w*|infect\w*|medicat\w*|medicine\w*|medical|prescri\w*|surger\w*|"
    r"surgical|dosage?|cancer|diabet\w*|chronic|disorder\w*|pain|cure\w*|"
    r"health\s+(?:issue|problem|condition)s?)\b", re.I)


class DataError(Exception):
    """Raised with a user-friendly message when the uploaded CSV is unusable."""


def _map_column(series, mapping, name, allowed, key=lambda s: s.str.strip().str.lower()):
    mapped = key(series).map(mapping)
    bad = series[mapped.isna()].unique()[:3]
    if len(bad):
        raise DataError(f"Column '{name}' has unexpected values such as {list(bad)}. Allowed: {allowed}.")
    return mapped


def load_and_validate(source):
    """Read a CSV (path or file-like), validate it, return (df, warnings)."""
    try:
        raw = pd.read_csv(source)
    except pd.errors.EmptyDataError:
        raise DataError("The file is empty. Upload a CSV with a header row and appointment rows.")
    except (pd.errors.ParserError, UnicodeDecodeError):
        raise DataError("The file could not be read as a CSV. Check the format and try again.")
    if raw.empty:
        raise DataError("The file has headers but no appointment rows.")
    raw.columns = [str(c).strip().lower() for c in raw.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise DataError(f"Missing required column(s): {', '.join(missing)}. "
                        f"Expected columns: {', '.join(REQUIRED_COLUMNS)}.")
    df = raw[REQUIRED_COLUMNS].copy()
    for c in ["department", "weekday", "time_slot", "sms_sent", "no_show"]:
        df[c] = df[c].astype(str)
    warnings = []

    df["weekday"] = _map_column(df["weekday"], _DAY_MAP, "weekday", "Monday-Sunday",
                                key=lambda s: s.str.strip().str[:3].str.lower())
    df["time_slot"] = _map_column(df["time_slot"], _SLOT_MAP, "time_slot", "Morning / Afternoon / Evening")
    df["sms_sent"] = _map_column(df["sms_sent"], _YN_MAP, "sms_sent", "Yes / No")
    df["no_show"] = _map_column(df["no_show"], _YN_MAP, "no_show", "Yes / No")
    df["department"] = df["department"].str.strip()

    df["days_booked_ahead"] = pd.to_numeric(df["days_booked_ahead"], errors="coerce")
    bad = df["days_booked_ahead"].isna() | (df["days_booked_ahead"] < 0)
    if bad.any():
        warnings.append(f"Dropped {int(bad.sum())} row(s) with a missing or negative days_booked_ahead.")
        df = df[~bad].copy()
    if df.empty:
        raise DataError("No usable rows remain after validation.")
    if df["appointment_id"].duplicated().any():
        warnings.append("Some appointment_id values are duplicated.")

    df["is_no_show"] = df["no_show"] == "Yes"
    df["weekday"] = pd.Categorical(df["weekday"], categories=WEEKDAYS, ordered=True)
    df["time_slot"] = pd.Categorical(df["time_slot"], categories=SLOTS, ordered=True)
    df["lead_bucket"] = pd.cut(df["days_booked_ahead"], bins=LEAD_BINS, labels=LEAD_LABELS)
    return df.reset_index(drop=True), warnings


def overall_rate(df):
    return round(float(df["is_no_show"].mean() * 100), 1)


def rate_by(df, col, drop_empty=False):
    """No-show rate per group. Groups with 0 appointments get NaN (never 0%)."""
    g = df.groupby(col, observed=False)["is_no_show"].agg(appointments="size", no_shows="sum")
    g["no_show_rate"] = (g["no_shows"] / g["appointments"].replace(0, np.nan) * 100).round(1)
    if drop_empty:
        g = g[g["appointments"] > 0]
    return g.reset_index()


def heatmap_tables(df):
    """Weekday x slot tables of no-show rate and appointment counts."""
    present = [d for d in WEEKDAYS if (df["weekday"] == d).any()]
    g = df.groupby(["weekday", "time_slot"], observed=False)["is_no_show"].agg(["size", "sum"])
    counts = g["size"].unstack("time_slot").reindex(index=present, columns=SLOTS).fillna(0).astype(int)
    nos = g["sum"].unstack("time_slot").reindex(index=present, columns=SLOTS).fillna(0)
    rate = (nos / counts.replace(0, np.nan) * 100).round(1)
    return rate, counts


def cell_table(df):
    rate, counts = heatmap_tables(df)
    r = rate.reset_index().melt(id_vars="weekday", var_name="time_slot", value_name="no_show_rate")
    c = counts.reset_index().melt(id_vars="weekday", var_name="time_slot", value_name="appointments")
    return r.merge(c, on=["weekday", "time_slot"])


def _table_text(t, col):
    lines = [f"{col},appointments,no_show_rate_pct"]
    for _, r in t.iterrows():
        if r["appointments"] == 0:
            lines.append(f"{r[col]},0,NO_DATA")
        else:
            tag = " LOW_SAMPLE" if r["appointments"] < MIN_SAMPLE else ""
            lines.append(f"{r[col]},{int(r['appointments'])},{r['no_show_rate']}{tag}")
    return "\n".join(lines)


def build_summary_data(df):
    """Aggregated figures only. No appointment_id, no raw rows."""
    parts = [f"Total appointments: {len(df)}. Overall no-show rate: {overall_rate(df)}%."]
    for col, title in [("weekday", "By weekday"), ("time_slot", "By time slot"),
                       ("lead_bucket", "By booking lead time"), ("sms_sent", "By SMS reminder sent")]:
        t = rate_by(df, col, drop_empty=(col == "weekday"))
        parts.append(f"{title}:\n{_table_text(t, col)}")
    cells = cell_table(df)
    cells = cells[cells["appointments"] >= MIN_SAMPLE].sort_values("no_show_rate", ascending=False)
    if not cells.empty:
        fmt = lambda x: f"{x.weekday} {x.time_slot}: {x.no_show_rate}% (n={int(x.appointments)})"
        parts.append("Highest weekday+slot cells (n>=5): " + "; ".join(fmt(x) for x in cells.head(3).itertuples()))
        parts.append("Lowest weekday+slot cells (n>=5): " + "; ".join(fmt(x) for x in cells.tail(3).itertuples()))
    empty = cell_table(df).query("appointments == 0")
    if len(empty):
        parts.append("Weekday+slot cells with no appointments: " +
                     ", ".join(f"{r.weekday} {r.time_slot}" for r in empty.itertuples()))
    return "\n\n".join(parts)


def build_reminder_data(df):
    """Tiny fact sheet for the reminder prompt (it needs far less data)."""
    sms = rate_by(df, "sms_sent").set_index("sms_sent")["no_show_rate"]
    lead = rate_by(df, "lead_bucket").dropna(subset=["no_show_rate"])
    worst = lead.sort_values("no_show_rate", ascending=False).iloc[0]
    g = lambda k: f"{sms.get(k)}%" if pd.notna(sms.get(k, np.nan)) else "n/a"
    return (f"Overall no-show rate: {overall_rate(df)}%. With SMS reminder: {g('Yes')}; without: {g('No')}. "
            f"Highest-risk booking lead time: {worst['lead_bucket']} ({worst['no_show_rate']}%).")


def find_medical_terms(text):
    return sorted({m.group(0).lower() for m in MEDICAL_PATTERN.finditer(text or "")})


def parse_templates(raw):
    """Parse the model's JSON into [{'label','text'}, x3]; raise ValueError if invalid."""
    try:
        obj = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        m = re.search(r"\{.*\}", raw or "", re.S)
        if not m:
            raise ValueError("No JSON found in AI output.")
        try:
            obj = json.loads(m.group(0))
        except json.JSONDecodeError:
            raise ValueError("AI output was not valid JSON.")
    items = obj.get("templates") if isinstance(obj, dict) else None
    if not isinstance(items, list) or len(items) != 3:
        raise ValueError("Expected exactly 3 templates.")
    out = []
    for i, it in enumerate(items, 1):
        if not isinstance(it, dict) or not isinstance(it.get("text"), str) or not it["text"].strip():
            raise ValueError(f"Template {i} is missing text.")
        out.append({"label": str(it.get("label") or f"Template {i}").strip(), "text": it["text"].strip()})
    return out
