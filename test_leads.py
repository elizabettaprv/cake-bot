from leads import run_save_lead

ANA = "+34600111222"
STRANGER = "+34600999888"

r1 = run_save_lead({"name": "Ана", "desired_date": "пятница", "confirmed": True}, ANA)
print("1:", r1)

r2 = run_save_lead({"lead_id": r1["lead_id"], "desired_date": "суббота"}, ANA)
print("2:", r2)

r3 = run_save_lead({"lead_id": r1["lead_id"], "desired_date": "понедельник"}, STRANGER)
print("3:", r3)

r4 = run_save_lead({"lead_id": "zzzz0000", "desired_date": "вторник"}, ANA)
print("4:", r4)