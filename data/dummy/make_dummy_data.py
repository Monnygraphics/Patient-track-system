"""Makes fictional test data: five CSV files plus load-dummy-data.sql."""
import csv, datetime as dt, json, pathlib, random

here = pathlib.Path(__file__).parent
random.seed(7)
tz = dt.timezone(dt.timedelta(hours=3))
NOW = dt.datetime.now(tz).replace(microsecond=0)

KEYS = ["registered", "with_doctor", "test_ordered", "sample_taken",
        "in_lab", "result_ready", "doctor_review", "summary_approved"]
EXPECTED = [5, 15, 5, 10, 45, 5, 15, 5]
WHO = [("Reception A", "reception"), ("Doctor A", "doctor"), ("Doctor A", "doctor"),
       ("Nurse A", "nurse"), ("Lab A", "lab"), ("Lab A", "lab"),
       ("Doctor A", "doctor"), ("Doctor A", "doctor")]

NAMES = [
    "Amina Wanjiru Otieno", "Brian Kiptoo Cheruiyot", "Cynthia Achieng Owino",
    "Daniel Mwangi Karanja", "Esther Nyambura Gitau", "Faith Chebet Rotich",
    "Mohammed Ahmed", "Mohamed Ahmed", "Hassan Juma Bakari",
    "Irene Moraa Nyakundi", "James Kariuki Njoroge", "Khadija Salim Omar",
    "Lucy Wambui Maina", "Grace Wanjiku Kamau", "Grace Wanjiku Kimau",
    "Martin Wekesa Barasa", "Nancy Atieno Ouko", "Peter Mutua Musyoka",
    "Purity Kendi Muriuki", "Samuel Lekishon Saitoti", "John Otieno Odhiambo",
    "John Otieno Odiambo", "Tabitha Nduku Kioko", "Victor Ochieng Were",
    "Winnie Jepkosgei Kiprono", "Yusuf Abdi Warsame", "Zawadi Mapenzi Katana",
    "Collins Simiyu Wafula", "Mercy Naliaka Wanyonyi", "Kevin Gathogo Ndirangu"]

# category, current step number (1 to 8), minutes in the current step
DELAYED = {1: (5, 70), 12: (2, 28), 18: (4, 22)}
MISSING = {5: 4, 16: 5}                 # step left behind while the next one is done
WAITING = [9, 24]                       # finished, summary not yet approved
APPROVED = [3, 11, 20, 26, 29]
NO_TEST = [24, 26, 29]
ON_TIME = {2: (1, 2), 4: (1, 1), 6: (2, 3), 8: (2, 4), 10: (2, 2), 13: (3, 1),
           14: (3, 1), 15: (4, 2), 17: (4, 1), 19: (4, 2), 7: (5, 12),
           21: (5, 5), 22: (5, 15), 23: (5, 8), 25: (6, 1), 27: (6, 1),
           28: (7, 3), 30: (7, 2)}

SUMMARY_TEXT = [
    ("Collect medicine at the pharmacy", "Pharmacy window 2", "Your next stop is the pharmacy.", ""),
    ("Return to the doctor", "Room 3", "The doctor is ready to see you.", "Wheelchair"),
    ("Book a follow-up visit", "Front desk", "Please book your next visit before you leave.", ""),
    ("Go home, follow-up as advised", "Front desk", "You are done for today.", ""),
    ("Wait for the nurse", "Waiting area B", "A nurse will call your name.", "Interpreter")]

def iso(minutes_ago):
    return (NOW - dt.timedelta(minutes=minutes_ago)).isoformat()

patients, tests, steps, calls, summaries = [], [], [], [], []
for pid in range(1, 31):
    status = ["pending"] * 8
    started, finished = [None] * 8, [None] * 8     # minutes ago
    skip = pid in NO_TEST
    if pid in DELAYED or pid in ON_TIME:
        cur, elapsed = DELAYED.get(pid) or ON_TIME[pid]
        status[cur - 1], started[cur - 1] = "in_progress", elapsed
        done, end = list(range(cur - 1)), elapsed
    elif pid in MISSING:
        gap = MISSING[pid] - 1
        done, end = [i for i in range(gap + 2) if i != gap], 3
    elif pid in WAITING:
        status[7], started[7] = "in_progress", 2
        done, end = list(range(7)), 2
    else:
        done, end = list(range(8)), random.randint(5, 40)
    if skip:
        for i in range(2, 7):
            status[i] = "not_needed"
        done = [i for i in done if i not in range(2, 7)]
    for i in reversed(done):                        # walk back in time
        took = random.randint(max(1, EXPECTED[i] // 2), EXPECTED[i])
        status[i], finished[i], started[i] = "done", end, end + took
        end += took
    checked_in = started[0]

    year = random.randint(1955, 2005)
    dob = dt.date(year, random.randint(1, 12), random.randint(1, 28))
    if pid == 1: dob = dt.date(1991, 4, 12)
    if pid == 7: dob = dt.date(1992, 2, 3)
    patients.append(dict(
        id=pid, full_name=NAMES[pid - 1], date_of_birth=dob.isoformat(),
        file_number=f"F-{pid:04d}", phone=f"0700 000 {pid:03d}",
        checked_in_at=checked_in,
        reason_for_visit=random.choice(["Fever", "Cough", "Headache", "Check-up", "Stomach pain"]) + " (fictional)",
        allergies=random.choice(["None recorded", "None recorded", "Penicillin (fictional)"]),
        doctor_notes="Fictional note for demo."))

    if status[2] == "done":
        sampled = status[3] == "done" or status[4] == "done"
        tests.append(dict(
            patient_id=pid,
            name=random.choice(["Full blood count", "Urine test", "Malaria test", "Blood sugar"]),
            urgency="urgent" if pid % 7 == 0 else "routine",
            sample_number=f"S-{1000 + pid}" if sampled else None,
            result="Fictional result for demo" if status[5] == "done" else None))

    for i, key in enumerate(KEYS):
        by, role = WHO[i] if status[i] == "done" else (None, None)
        steps.append(dict(patient_id=pid, key=key, status=status[i],
                          started_at=started[i], finished_at=finished[i], by=by, role=role))

    row = dict(patient_id=pid, status="pending", draft=None, next_step="", go_to="",
               tell_patient="", help_needed="", approved_by=None, approved_at=None)
    if pid in APPROVED:
        n, g, t, h = SUMMARY_TEXT[APPROVED.index(pid)]
        row.update(status="approved", next_step=n, go_to=g, tell_patient=t,
                   help_needed=h, approved_by="Doctor A", approved_at=finished[7])
    if pid == 9:
        row["draft"] = json.dumps(dict(next_step="Return to the doctor", go_to="Room 3",
                                       tell_patient="We will call your name.", help_needed=""))
    summaries.append(row)

calls = [
    dict(id=1, patient_id=1, step="in_lab", note="Still processing", by="Reception A", at=12),
    dict(id=2, patient_id=18, step="sample_taken", note="No answer", by="Reception A", at=4)]

TIME_COLS = {"checked_in_at", "started_at", "finished_at", "at", "approved_at"}
tables = [("patients", patients), ("tests", tests), ("steps", steps),
          ("calls", calls), ("summaries", summaries)]

for n, (name, rows) in enumerate(tables, 1):
    with open(here / f"{n}-{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if v is None else iso(v) if k in TIME_COLS else v)
                        for k, v in r.items()})

def lit(col, v):
    if v is None:
        return "null"
    if col in TIME_COLS:
        return f"now() - interval '{v} minutes'"
    if isinstance(v, int):
        return str(v)
    return "'" + v.replace("'", "''") + "'"

sql = ["-- Fictional dummy data for Patient Track System.",
       "-- Run once on empty tables. Times are counted back from the moment you run it.", "", "begin;"]
for name, rows in tables:
    cols = list(rows[0])
    sql.append("")
    sql.append(f"insert into public.{name} (" + ", ".join(f'"{c}"' for c in cols) + ") values")
    sql.append(",\n".join("(" + ", ".join(lit(c, r[c]) for c in cols) + ")" for r in rows) + ";")
sql += ["",
 "select setval(pg_get_serial_sequence('public.patients', 'id'), 30);",
 "select setval(pg_get_serial_sequence('public.calls', 'id'), 2);",
 "", "commit;", "",
 "-- Check. Expected: 30, 30, 240, 0, 3, 2, 5, 3, 2",
 "with e (key, n, mins) as (values",
 "  " + ", ".join(f"('{k}',{i + 1},{m})" for i, (k, m) in enumerate(zip(KEYS, EXPECTED))) + ")",
 "select",
 "  (select count(*) from patients) as patients,",
 "  (select count(*) from summaries) as summaries,",
 "  (select count(*) from steps) as steps,",
 "  (select count(*) from (select patient_id from steps group by patient_id",
 "     having count(*) <> 8) x) as wrong_step_count,",
 "  (select count(*) from steps s join e using (key) where s.status = 'in_progress'",
 "     and now() - s.started_at > make_interval(mins => e.mins)) as delayed,",
 "  (select count(distinct a.patient_id) from steps a join e ea on ea.key = a.key",
 "     join steps b on b.patient_id = a.patient_id join e eb on eb.key = b.key and eb.n > ea.n",
 "     where a.status in ('pending','in_progress') and b.status = 'done') as missing_update,",
 "  (select count(*) from summaries where status = 'approved') as approved,",
 "  (select count(*) from steps where key = 'test_ordered' and status = 'not_needed') as no_test,",
 "  (select count(*) from steps s join summaries m using (patient_id)",
 "     where s.key = 'summary_approved' and s.status = 'in_progress'",
 "     and m.status = 'pending') as waiting_summary;", ""]
(here / "load-dummy-data.sql").write_text("\n".join(sql), encoding="utf-8")
print({name: len(rows) for name, rows in tables})
