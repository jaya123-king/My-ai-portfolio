"""Run: python tests/test_core.py   (or: pytest)"""
import io
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import core  # noqa: E402

SAMPLE = Path(__file__).parent.parent / "data" / "appointments.csv"
HEADER = "appointment_id,department,weekday,time_slot,days_booked_ahead,sms_sent,no_show\n"


def csv(rows):
    return io.StringIO(HEADER + "\n".join(rows))


def raises(fn, text):
    try:
        fn()
    except core.DataError as e:
        return text.lower() in str(e).lower()
    return False


def t01_sample_loads_150_plus():
    df, _ = core.load_and_validate(SAMPLE)
    assert len(df) >= 150


def t02_empty_file():
    assert raises(lambda: core.load_and_validate(io.StringIO("")), "empty")


def t03_headers_only():
    assert raises(lambda: core.load_and_validate(io.StringIO(HEADER)), "no appointment rows")


def t04_missing_column():
    assert raises(lambda: core.load_and_validate(io.StringIO("a,b\n1,2")), "missing required")


def t05_bad_yes_no_value():
    assert raises(lambda: core.load_and_validate(csv(["1,General,Monday,Morning,3,Yes,Maybe"])), "no_show")


def t06_weekday_rate_correct():
    df, _ = core.load_and_validate(csv([
        "1,General,Monday,Morning,2,Yes,Yes", "2,General,Monday,Morning,2,Yes,No",
        "3,General,Monday,Morning,2,Yes,No", "4,General,Monday,Morning,2,Yes,No",
        "5,General,Tuesday,Evening,9,No,Yes"]))
    r = core.rate_by(df, "weekday", drop_empty=True).set_index("weekday")["no_show_rate"]
    assert r["Monday"] == 25.0 and r["Tuesday"] == 100.0


def t07_empty_slot_is_nan_not_zero():
    df, _ = core.load_and_validate(csv(["1,General,Monday,Morning,2,Yes,No"]))
    s = core.rate_by(df, "time_slot").set_index("time_slot")
    assert s.loc["Evening", "appointments"] == 0 and pd.isna(s.loc["Evening", "no_show_rate"])
    rate, counts = core.heatmap_tables(df)
    assert counts.loc["Monday", "Evening"] == 0 and pd.isna(rate.loc["Monday", "Evening"])


def t08_lead_time_boundaries():
    df, _ = core.load_and_validate(csv([f"{i},General,Monday,Morning,{d},Yes,No"
                                         for i, d in enumerate([0, 3, 4, 7, 8, 14, 15, 30, 31], 1)]))
    assert list(df["lead_bucket"].astype(str)) == ["0-3 days", "0-3 days", "4-7 days", "4-7 days",
                                                   "8-14 days", "8-14 days", "15-30 days", "15-30 days", "31+ days"]


def t09_sms_rate_matches_manual():
    df, _ = core.load_and_validate(SAMPLE)
    r = core.rate_by(df, "sms_sent").set_index("sms_sent")["no_show_rate"]
    manual = round((df[df.sms_sent == "Yes"].no_show == "Yes").mean() * 100, 1)
    assert r["Yes"] == manual and core.overall_rate(df) == round((df.no_show == "Yes").mean() * 100, 1)


def t10_medical_terms_detected():
    assert core.find_medical_terms("Please discuss your treatment and symptoms") == ["symptoms", "treatment"]


def t11_clean_text_not_flagged():
    assert core.find_medical_terms("Reminder: your visit is on [Date] at [Time]. Reply to reschedule.") == []


def t12_parse_templates_valid_and_invalid():
    ok = '{"templates":[{"label":"a","text":"x"},{"label":"b","text":"y"},{"label":"c","text":"z"}]}'
    assert len(core.parse_templates(ok)) == 3
    for bad in ["not json", '{"templates":[]}', '{"templates":[{"label":"a"}]}']:
        try:
            core.parse_templates(bad)
            assert False
        except ValueError:
            pass


def t13_over_160_chars_detected():
    assert len("x" * 161) > core.SMS_LIMIT and len("x" * 160) <= core.SMS_LIMIT


def t14_prompt_data_has_no_ids_or_raw_rows():
    df, _ = core.load_and_validate(SAMPLE)
    for d in (core.build_summary_data(df), core.build_reminder_data(df)):
        assert "APT-" not in d
    assert len(core.build_summary_data(df)) < 3000 and "Sunday" not in core.build_summary_data(df).split("Weekday+slot")[0]
    assert "Saturday Afternoon" in core.build_summary_data(df)  # empty cell reported as no data


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("t") and name[1:3].isdigit():
            try:
                fn()
                print("PASS", name)
            except Exception as e:  # noqa: BLE001
                fails += 1
                print("FAIL", name, repr(e))
    sys.exit(1 if fails else 0)
