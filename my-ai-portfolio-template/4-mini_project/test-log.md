# Test Log

Logic tests: `python tests/test_core.py` (no API key needed). LLM tests: run manually in the app with a real `GROQ_API_KEY`.

## A. Automated (pandas / validation / guardrails)
| # | Input / scenario | Expected | Result |
|---|---|---|---|
| 1 | Bundled sample CSV | Loads, at least 150 rows | PASS |
| 2 | Completely empty file | Clear "file is empty" error | PASS |
| 3 | Headers only, no rows | "no appointment rows" error | PASS |
| 4 | Wrong columns (`a,b`) | "Missing required column(s)" error | PASS |
| 5 | `no_show = Maybe` | Error naming the column | PASS |
| 6 | 5 hand-made rows | Monday = 25.0%, Tuesday = 100.0% | PASS |
| 7 | **Edge: slot with no appointments** | Rate is blank (NaN), never 0% | PASS |
| 8 | Lead times 0,3,4,7,8,14,15,30,31 | Correct bucket boundaries | PASS |
| 9 | SMS and overall rate vs manual pandas calc | Identical | PASS |
| 10 | Text with "treatment", "symptoms" | Flagged by medical filter | PASS |
| 11 | Normal reminder text | Not flagged | PASS |
| 12 | Template JSON valid / invalid | Parses / raises ValueError | PASS |
| 13 | **Edge: 161-char template** | Detected as over limit | PASS |
| 14 | Prompt data | No `APT-` IDs, no raw rows, empty cells reported | PASS |

## B. AI-layer tests with a MOCKED Groq client (`python tests/test_ai.py`)
These check my retry/guardrail code, not the real model's quality.
| # | Scenario | Expected | Result |
|---|---|---|---|
| 21 | Model returns a 170-char template, then a good set | Retried once; final set all <= 160 | PASS |
| 22 | Model keeps returning a 170-char template | Returned so the UI shows a red "too long" error | PASS |
| 23 | Template mentions "treatment" | Blocked with a clear error | PASS |
| 24 | Model returns non-JSON | Clear "no valid templates" error | PASS |
| 25 | Summary mentions "treatment", retry is clean | Clean retry is shown | PASS |
| 26 | Summary mentions "diagnosis" twice | Blocked, nothing shown | PASS |
| 27 | All 3 prompt files | Forbid medical advice, restrict to given data | PASS |

## C. Manual LIVE LLM tests (fill in after running the deployed app) (fill in after running the live app)
| # | Scenario | Expected | Result |
|---|---|---|---|
| 15 | Sample CSV, click "Generate AI insights" | Summary, 3 templates, ops list shown | TO RUN |
| 16 | All 3 templates | Each shows a char count, all <= 160 | TO RUN |
| 17 | Remove API key | Clear "GROQ_API_KEY not found" message | TO RUN |
| 18 | Invalid key | "Groq rejected the API key" message | TO RUN |
| 19 | Disconnect internet | "Could not reach the Groq API" message | TO RUN |
| 20 | Skim all AI text | No medical advice, diagnoses or treatments | TO RUN |

## D. Prompt improvement (ONE change) - fill in honestly
- **Change made:** _e.g. lowered the template limit in `02_reminder_templates.txt` from "under 160" to "under 150"._
- **Before:** _run `python scripts/eval_prompt.py prompts/02_reminder_templates.txt 10`; paste the final summary line._
- **After:** _edit the prompt, run the same command again; paste the summary line._
- **Did it help?** _Report the real numbers, even if the answer is "no" or "not clearly"._
