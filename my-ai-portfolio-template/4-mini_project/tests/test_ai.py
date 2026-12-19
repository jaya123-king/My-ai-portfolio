"""AI-layer tests with a MOCKED Groq client (no network, no key).
They verify our guardrails/retry logic, not the real model's quality.
Run: python tests/test_ai.py"""
import json
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
try:
    import groq  # noqa: F401
except ImportError:  # stub so ai.py imports without the package installed
    g = types.ModuleType("groq")
    for n in ["AuthenticationError", "RateLimitError", "APIConnectionError", "APIStatusError"]:
        setattr(g, n, type(n, (Exception,), {}))
    g.Groq = object
    sys.modules["groq"] = g
import ai  # noqa: E402

OK = {"templates": [{"label": "A", "text": "Hi! Reminder: visit at [Clinic] on [Date] [Time]. Reply to reschedule."},
                    {"label": "B", "text": "See you at [Clinic] on [Date]. Cannot come? Call us to rebook."},
                    {"label": "C", "text": "Booked ahead: [Clinic], [Date] [Time]. Please confirm or rebook."}]}
LONG = json.loads(json.dumps(OK))
LONG["templates"][1]["text"] = "x" * 170
MED = json.loads(json.dumps(OK))
MED["templates"][0]["text"] = "Please bring details of your treatment to [Clinic]."


def feed(responses):
    calls = []
    def fake(api_key, system, user, **kw):
        calls.append(user)
        return responses[min(len(calls) - 1, len(responses) - 1)]
    ai._chat = fake
    return calls


def raises_ai(fn, text=""):
    try:
        fn()
    except ai.AIError as e:
        return text.lower() in str(e).lower()
    return False


def a01_long_template_retried_then_ok():
    calls = feed([json.dumps(LONG), json.dumps(OK)])
    out = ai.generate_reminders("k", "facts")
    assert len(calls) == 2 and all(len(t["text"]) <= 160 for t in out) and "exceeded" in calls[1]


def a02_still_long_after_retry_is_returned_for_ui_flag():
    feed([json.dumps(LONG)])
    out = ai.generate_reminders("k", "facts")
    assert any(len(t["text"]) > 160 for t in out)


def a03_medical_reminders_blocked():
    feed([json.dumps(MED)])
    assert raises_ai(lambda: ai.generate_reminders("k", "facts"), "blocked")


def a04_invalid_json_gives_clear_error():
    feed(["sorry, no json"])
    assert raises_ai(lambda: ai.generate_reminders("k", "facts"), "valid reminder")


def a05_text_medical_then_clean_retry():
    calls = feed(["Patients need treatment advice.", "Fridays have the highest no-show rate."])
    assert ai.generate_text("k", "01_patterns_summary.txt", "data").startswith("Fridays") and len(calls) == 2


def a06_text_medical_twice_blocked():
    feed(["Diagnosis matters.", "Diagnosis still matters."])
    assert raises_ai(lambda: ai.generate_text("k", "01_patterns_summary.txt", "d"), "blocked")


def a07_prompts_forbid_medical_and_exist():
    for f in ["01_patterns_summary.txt", "02_reminder_templates.txt", "03_operational_changes.txt"]:
        t = ai.load_prompt(f).lower()
        assert "medical advice" in t and "only" in t


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("a") and name[1:3].isdigit():
            try:
                fn(); print("PASS", name)
            except Exception as e:  # noqa: BLE001
                fails += 1; print("FAIL", name, repr(e))
    sys.exit(1 if fails else 0)
