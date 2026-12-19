"""All LLM calls go through the Groq API. The LLM only writes words;
every number it sees was computed by pandas in core.py."""
import os
from pathlib import Path

import groq
from groq import Groq

from core import SMS_LIMIT, find_medical_terms, parse_templates

MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
PROMPT_DIR = Path(__file__).parent / "prompts"


class AIError(Exception):
    """User-friendly AI failure."""


def load_prompt(name):
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def _chat(api_key, system, user, json_mode=False, temperature=0.4):
    client = Groq(api_key=api_key, timeout=30)
    kwargs = {"response_format": {"type": "json_object"}} if json_mode else {}
    if "gpt-oss" in MODEL:
        kwargs["reasoning_effort"] = "low"   # less hidden thinking, faster
    try:
        r = client.chat.completions.create(
            model=MODEL, temperature=temperature, max_tokens=2500,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            **kwargs)
    except groq.AuthenticationError:
        raise AIError("Groq rejected the API key. Check GROQ_API_KEY in your secrets or .env.")
    except groq.RateLimitError:
        raise AIError("Groq rate limit reached. Wait a minute and try again.")
    except groq.APIConnectionError:
        raise AIError("Could not reach the Groq API. Check your internet connection.")
    except groq.APIStatusError as e:
        raise AIError(f"Groq API error (status {e.status_code}). Please try again.")
    text = (r.choices[0].message.content or "").strip()
    if not text:
        raise AIError("The AI returned an empty answer. Please try again.")
    return text


def generate_text(api_key, prompt_file, data):
    """Free-text answer; rejected (after one retry) if it contains medical wording."""
    system = load_prompt(prompt_file)
    user = "Aggregated clinic figures:\n" + data
    text = _chat(api_key, system, user)
    bad = find_medical_terms(text)
    if bad:
        text = _chat(api_key, system, user + "\n\nYour last answer used forbidden medical wording ("
                     + ", ".join(bad) + "). Rewrite it with only scheduling language.")
        if find_medical_terms(text):
            raise AIError("Blocked: the AI output kept mentioning medical topics, so it was not shown.")
    return text


def generate_reminders(api_key, data):
    """Return 3 templates. Retries once if any is >160 chars or non-compliant."""
    system = load_prompt("02_reminder_templates.txt")
    user = "Facts:\n" + data
    last, last_bad, feedback = None, [], ""
    for _ in range(2):
        raw = _chat(api_key, system, user + feedback, json_mode=True, temperature=0.6)
        try:
            templates = parse_templates(raw)
        except ValueError as e:
            feedback = f"\n\nYour last reply was invalid ({e}) Return ONLY the required JSON."
            continue
        last = templates
        last_bad = find_medical_terms(" ".join(t["text"] for t in templates))
        too_long = [i + 1 for i, t in enumerate(templates) if len(t["text"]) > SMS_LIMIT]
        if not last_bad and not too_long:
            return templates
        feedback = "\n\nFix these problems and return the JSON again: "
        if last_bad:
            feedback += f"remove medical words ({', '.join(last_bad)}). "
        if too_long:
            feedback += f"template(s) {too_long} exceeded {SMS_LIMIT} characters; keep each under 150."
    if last is None:
        raise AIError("The AI did not return valid reminder templates. Please try again.")
    if last_bad:
        raise AIError("Blocked: reminder templates contained medical wording, so they were not shown.")
    return last  # may still contain >160-char templates; the UI flags those clearly
