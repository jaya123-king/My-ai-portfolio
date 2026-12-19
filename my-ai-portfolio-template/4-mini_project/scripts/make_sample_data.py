"""Generate the SYNTHETIC sample dataset (no real patient data)."""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
N = 320
depts = ["General", "Dental", "Eye", "Skin", "Pediatrics"]
dept_p = [.35, .20, .15, .15, .15]
days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
day_p = [.20, .17, .17, .17, .19, .10]
buckets = [(0, 3), (4, 7), (8, 14), (15, 30), (31, 45)]
rows = []
for i in range(N):
    d = rng.choice(days, p=day_p)
    # Saturday clinic runs mornings only -> Sat Afternoon/Evening have no appointments
    slot = "Morning" if d == "Saturday" else rng.choice(["Morning", "Afternoon", "Evening"], p=[.45, .35, .20])
    b = rng.choice(5, p=[.25, .30, .20, .15, .10])
    lead = int(rng.integers(buckets[b][0], buckets[b][1] + 1))
    sms = rng.random() < 0.7
    p = (0.10 + {"Monday": .05, "Friday": .07, "Saturday": .03}.get(d, 0)
         + {"Morning": -.03, "Afternoon": 0, "Evening": .08}[slot]
         + [-.04, 0, .04, .10, .14][b] - (.09 if sms else 0))
    p = min(max(p, .02), .6)
    rows.append({
        "appointment_id": f"APT-{i+1:04d}",
        "department": rng.choice(depts, p=dept_p),
        "weekday": d, "time_slot": slot, "days_booked_ahead": lead,
        "sms_sent": "Yes" if sms else "No",
        "no_show": "Yes" if rng.random() < p else "No",
    })
out = Path(__file__).parent.parent / "data" / "appointments.csv"
pd.DataFrame(rows).to_csv(out, index=False)
print(f"Wrote {len(rows)} rows to {out}")
