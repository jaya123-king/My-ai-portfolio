"""Measure first-attempt reminder quality for a prompt file (needs GROQ_API_KEY).
Use for the ONE-prompt-change experiment:
  python scripts/eval_prompt.py prompts/02_reminder_templates.txt        # BEFORE
  (edit the prompt)
  python scripts/eval_prompt.py prompts/02_reminder_templates.txt        # AFTER
Counts templates over 160 chars and templates with medical words, with NO retries."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from dotenv import load_dotenv  # noqa: E402

import ai  # noqa: E402
import core  # noqa: E402

load_dotenv()
RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 10
system = Path(sys.argv[1] if len(sys.argv) > 1 else "prompts/02_reminder_templates.txt").read_text(encoding="utf-8")
df, _ = core.load_and_validate(Path(__file__).parent.parent / "data" / "appointments.csv")
facts = "Facts:\n" + core.build_reminder_data(df)
total = long_n = med_n = bad_json = 0
for i in range(RUNS):
    try:
        t = core.parse_templates(ai._chat(os.environ["GROQ_API_KEY"], system, facts, json_mode=True, temperature=0.6))
    except (ValueError, ai.AIError) as e:
        bad_json += 1; print(f"run {i+1}: invalid ({e})"); continue
    for x in t:
        total += 1
        long_n += len(x["text"]) > core.SMS_LIMIT
        med_n += bool(core.find_medical_terms(x["text"]))
    print(f"run {i+1}: lengths {[len(x['text']) for x in t]}")
print(f"\nRuns={RUNS} invalid={bad_json} templates={total} over160={long_n} medical={med_n}")
