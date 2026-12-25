import random
from datetime import date, timedelta
from pathlib import Path
import pandas as pd

SEED = 42
rng = random.Random(SEED)
Path("data").mkdir(exist_ok=True)

AGE_GROUPS = ["18-24", "25-34", "35+"]
REGIONS = ["Marmara", "Aegean", "Central Anatolia", "Mediterranean", "Black Sea"]
FOLLOW_UP = ["Active", "Inactive"]
TRIMESTERS = ["First", "Second", "Third", "Unknown"]
SERVICES = [
    ("Routine Check-up", "Antenatal Care"),
    ("Detail Ultrasound", "Imaging"),
    ("OB-GYN Consultation", "Consultation"),
    ("Lab Panel", "Diagnostics"),
]
STATUSES = ["Completed", "Missed", "Cancelled", "Rescheduled"]
STATUS_WEIGHTS = [0.550, 0.299, 0.093, 0.058]

users = [
    {
        "User_Key": f"U{i:04d}",
        "Age_Group": rng.choices(AGE_GROUPS, weights=[0.25, 0.58, 0.17])[0],
        "Region_Group": rng.choices(REGIONS, weights=[0.30, 0.20, 0.22, 0.15, 0.13])[0],
        "Reminder_Opt_In": rng.choices(["Yes", "No"], weights=[0.78, 0.22])[0],
        "Follow_Up_Status": rng.choices(FOLLOW_UP, weights=[0.76, 0.24])[0],
    }
    for i in range(1, 351)
]

start_date = date(2025, 1, 1)
rows = []
for i in range(1, 1001):
    u = rng.choice(users)
    svc_type, svc_cat = rng.choice(SERVICES)
    trimester = rng.choices(TRIMESTERS, weights=[0.28, 0.36, 0.28, 0.08])[0]
    sched_date = start_date + timedelta(days=rng.randint(0, 364))

    if u["Follow_Up_Status"] == "Inactive" and rng.random() < 0.65:
        status = rng.choices(["Missed", "Cancelled", "Completed"], weights=[0.65, 0.20, 0.15])[0]
    elif u["Reminder_Opt_In"] == "Yes" and rng.random() < 0.68:
        status = rng.choices(STATUSES, weights=[0.74, 0.14, 0.06, 0.06])[0]
    else:
        status = rng.choices(STATUSES, weights=STATUS_WEIGHTS)[0]

    reminders_sent = rng.randint(1, 3) if u["Reminder_Opt_In"] == "Yes" else rng.choices([0, 1], weights=[0.85, 0.15])[0]

    if status == "Completed":
        delay_days = rng.choices([0, 1, 2, 3, 5, 7], weights=[0.65, 0.12, 0.09, 0.06, 0.05, 0.03])[0]
        actual_date = (sched_date + timedelta(days=delay_days)).isoformat()
    elif status == "Rescheduled":
        delay_days = rng.randint(3, 21)
        actual_date = (sched_date + timedelta(days=delay_days)).isoformat()
    else:
        delay_days = None
        actual_date = None

    rows.append({
        "Appointment_Key": f"A{i:04d}",
        "User_Key": u["User_Key"],
        "Age_Group": None if rng.random() < 0.023 else u["Age_Group"],
        "Region_Group": None if rng.random() < 0.030 else u["Region_Group"],
        "Reminder_Opt_In": u["Reminder_Opt_In"],
        "Follow_Up_Status": u["Follow_Up_Status"],
        "Scheduled_Date": sched_date.isoformat(),
        "Actual_Date": actual_date,
        "Service_Type": svc_type,
        "Service_Category": svc_cat,
        "Trimester": trimester,
        "Reminder_Sent_Count": reminders_sent,
        "Delay_Days": delay_days,
        "Appointment_Status": status,
    })

df = pd.DataFrame(rows)
df_raw = pd.concat([df, df.sample(n=15, random_state=SEED)], ignore_index=True)
df_raw.to_csv("data/synthetic_appointments_raw.csv", index=False)
print(f"Uretildi: {len(df_raw)} satir")
