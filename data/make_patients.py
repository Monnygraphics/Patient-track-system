"""Writes data/patients.json: 30 fictional patients with times as "minutes ago"."""
import datetime as dt, json, pathlib, random

random.seed(7)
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

DELAYED = {1: (5, 70), 12: (2, 28), 18: (4, 22)}     # patient: (step, minutes in it)
MISSING = {5: 4, 16: 5}                              # step left behind
WAITING = [9, 24]                                    # finished, summary not approved
APPROVED = [3, 11, 20, 26, 29]
NO_TEST = [24, 26, 29]
ON_TIME = {2: (1, 0), 4: (1, 0), 6: (2, 0), 8: (2, 1), 10: (2, 0), 13: (3, 0),
           14: (3, 0), 15: (4, 0), 17: (4, 0), 19: (4, 0), 7: (5, 8),
           21: (5, 2), 22: (5, 11), 23: (5, 5), 25: (6, 0), 27: (6, 0),
           28: (7, 0), 30: (7, 0)}
SUMMARIES = [
    ("Collect medicine at the pharmacy", "Pharmacy window 2", "Your next stop is the pharmacy.", ""),
    ("Return to the doctor", "Room 3", "The doctor is ready to see you.", "Wheelchair"),
    ("Book a follow-up visit", "Front desk", "Please book your next visit before you leave.", ""),
    ("Go home, follow up as advised", "Front desk", "You are done for today.", ""),
    ("Wait for the nurse", "Waiting area B", "A nurse will call your name.", "Interpreter")]

patients = []
for pid in range(1, 31):
    status, started, finished = ["pending"] * 8, [None] * 8, [None] * 8
    if pid in DELAYED or pid in ON_TIME:
        cur, elapsed = DELAYED.get(pid) or ON_TIME[pid]
        status[cur - 1], started[cur - 1] = "in_progress", elapsed
        done, end = list(range(cur - 1)), elapsed
    elif pid in MISSING:
        gap = MISSING[pid] - 1
        done, end = [i for i in range(gap + 2) if i != gap], 3
    elif pid in WAITING:
        status[7], started[7] = "in_progress", 0
        done, end = list(range(7)), 0
    else:
        done, end = list(range(8)), random.randint(5, 40)
    if pid in NO_TEST:
        for i in range(2, 7):
            status[i] = "not_needed"
        done = [i for i in done if i not in range(2, 7)]
    for i in reversed(done):
        took = random.randint(max(1, EXPECTED[i] // 2), EXPECTED[i])
        status[i], finished[i], started[i] = "done", end, end + took
        end += took

    dob = dt.date(random.randint(1955, 2005), random.randint(1, 12), random.randint(1, 28))
    dob = {1: dt.date(1991, 4, 12), 7: dt.date(1992, 2, 3)}.get(pid, dob)
    test = None
    if status[2] == "done":
        test = {"name": random.choice(["Full blood count", "Urine test", "Malaria test", "Blood sugar"]),
                "urgency": "urgent" if pid % 7 == 0 else "routine",
                "sample_number": f"S-{1000 + pid}" if "done" in status[3:5] else None,
                "result": "Fictional result for demo" if status[5] == "done" else None}
    steps = []
    for i, key in enumerate(KEYS):
        s = {"key": key, "status": status[i]}
        if started[i] is not None:
            s["started_minutes_ago"] = started[i]
        if finished[i] is not None:
            s.update(finished_minutes_ago=finished[i], by=WHO[i][0], role=WHO[i][1])
        steps.append(s)
    summary = {"status": "pending", "next_step": "", "go_to": "", "tell_patient": "", "help_needed": ""}
    if pid in APPROVED:
        n, g, t, h = SUMMARIES[APPROVED.index(pid)]
        summary = {"status": "approved", "next_step": n, "go_to": g, "tell_patient": t, "help_needed": h,
                   "approved_by": "Doctor A", "approved_minutes_ago": finished[7]}
    patients.append({
        "id": pid, "full_name": NAMES[pid - 1], "date_of_birth": dob.isoformat(),
        "file_number": f"F-{pid:04d}", "phone": f"0700 000 {pid:03d}",
        "checked_in_minutes_ago": started[0],
        "reason_for_visit": random.choice(["Fever", "Cough", "Headache", "Check-up", "Stomach pain"]) + " (fictional)",
        "allergies": random.choice(["None recorded", "None recorded", "Penicillin (fictional)"]),
        "doctor_notes": "Fictional note for demo.", "test": test, "steps": steps, "summary": summary})

out = pathlib.Path(__file__).with_name("patients.json")
out.write_text(json.dumps({"patients": patients}, indent=1), encoding="utf-8")
print(f"wrote {len(patients)} patients")
