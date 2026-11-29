# Patient Track System: Team Build Plan

Claude Impact Lab: Health, Nairobi. Problem 6, Front desk and outreach. **Fictional data only.**

This file is the team's single source of truth. If something changes, change it here and tell everyone.

## Changes on build night (these override the sections below)

1. Built for **Guru Nanak Ramgarhia Sikh Hospital** as a prototype with fictional data. Hospital name, steps, rooms, waiting times, lab extension and quick messages are in `hospital.json`.
2. **"Call lab" is now "Notify".** Reception or a nurse sends an in-app message to the lab or doctor, who replies from a fixed list. The desk phone is still there for calls.
3. The `calls` table and endpoint are replaced by `messages`: `POST /api/patients/{id}/messages` with `{"by": "", "note": ""}`, `POST /api/messages/{id}/reply` with `{"by": "", "reply": ""}`, and `GET /api/messages`.
4. A live map of the visit sits above the step list. Position follows recorded steps.
5. Summaries use templates only. AI drafting and `.env.example` are not built.
6. `db.py` functions take a database connection first, and demo data comes from `data/make_patients.py`.
7. Added after a stress test (`docs/STRESS-TEST.md`): hospital styling, a desk board (`GET /api/board`) and a "Say to the patient" line.
8. On-screen demo labels were removed at the lead's request. Doctor, lab and nurse views open on their own queue.
9. Added a menu, patient registration, patient list, messages, reports, settings and help. Login comes later.

---

## 0. Read this first (5 minutes)

1. Read sections 1 to 8 and Part 2 (detailed specification). Everyone must know the shared rules.
2. Find your role in section 10.
3. Clone the repo, switch to your branch, paste your prompt into Claude.
4. Edit only your own files (section 9). This prevents merge conflicts.
5. Push small and often.

| Role | Branch | Name |
|---|---|---|
| P1: Data and database | `data` | ______ |
| P2: Backend | `backend` | ______ |
| P3: Front desk screen | `frontend` | ______ |
| P4: Staff screens and summary | `staff` | ______ |
| P5: Lead, QA, pitch | `docs` | Monny |

---

## 1. The idea

**Problem:** A patient asks, "Where are my results?" Reception does not know.

**Solution:** An Uber-style tracker. Reception searches a patient, confirms who they are and sees a live roadmap of the visit. Late steps turn red. Reception can call the lab and log the answer. A doctor-approved summary says what happens next.

**Pitch:** Reception knows where every patient is, what comes next and what to tell them, in one search.

**What we are not building:** full medical records, billing, appointment booking, a phone app, or connections to real hospital systems.

---

## 1A. The app idea in full

### The problem today (to confirm with hospital staff)
Reception is the first place patients go, but it may not know what happened after registration. Staff walk, call or ask around. Patients wait without information.

### Before and after

| Question at the desk | Without the app | With the app |
|---|---|---|
| Where are my results? | Ask the lab or walk there | Search and read the current step |
| Is something stuck? | Found out when the patient complains | Late step turns red |
| Is this the right person? | Rely on a name | Check name, birth date, file number, check-in time |
| What happens next? | Find the doctor | Read the approved summary |

### Users and what they need

| User | Need | Main action |
|---|---|---|
| Receptionist | Answer the patient quickly and safely | Search, verify, read, call lab |
| Nurse (may also cover reception) | Care details and sample progress | Switch view, complete sample step |
| Lab staff | Show test progress with little effort | One tap per step |
| Doctor | Control what reception is told | Draft, edit, approve summary |
| Patient (does not use the app) | A clear, honest answer | Asks at the desk |

### User stories
1. As a receptionist, I search by name so I can find the patient standing in front of me.
2. As a receptionist, I see lookalike warnings so I do not open the wrong record.
3. As a receptionist, I see expected and actual time so I know when to follow up.
4. As a receptionist, I log my call to the lab so the next person knows what was said.
5. As a lab worker, I complete a step in one tap.
6. As a doctor, I approve a short summary so private notes stay private.

---

## 2. Rules from the brief

- Fictional data only. No real patient data, ever.
- Open source, donated to the hospital (add an MIT `LICENSE`).
- Staff decide, not the tool. Claude only drafts. A human approves.
- Works on a closed network. The whole app must run with the internet off. Claude drafting is an optional extra, off by default. Templates are the default.
- Hand in by **5:00 AM**: repo plus a 2-minute recording.

## 3. Judging (100 points)

| Criterion | Points | How we earn it |
|---|---|---|
| Task improvement | 30 | One search answers the patient. Show before and after. |
| Accuracy | 25 | Right patient, correct step, correct delay flag, tests pass |
| Privacy and staff review | 20 | Server hides clinical data from reception. Doctor approval. |
| Usability | 15 | Large search box, clear colours plus text labels, few clicks |
| Cost and upkeep | 10 | Runs on one ordinary PC, SQLite, no paid service needed |

---

## 4. Main user flow

1. Receptionist types up to three names, or a file number.
2. Matches show full name, age, date of birth, file number and check-in time.
3. Similar names show a warning (example: Mohammed Ahmed and Mohamed Ahmed). **Flag, never merge.**
4. Receptionist confirms identity and opens the profile.
5. The roadmap shows every step, expected time and actual time.
6. A late step turns red with a **Call lab** button, the extension and a note box.
7. After doctor approval, the front desk summary appears. Before that: **"Summary pending"**.

---

## 5. Roadmap steps

Expected times are demo assumptions. Ask Dr Vinita or hospital staff to correct them.

| # | Key | Reception label | Completed by | Expected (min) |
|---|---|---|---|---|
| 1 | `registered` | Registered | reception | 5 |
| 2 | `with_doctor` | With doctor | doctor | 15 |
| 3 | `test_ordered` | Lab test ordered | doctor | 5 |
| 4 | `sample_taken` | Sample taken | nurse, lab | 10 |
| 5 | `in_lab` | In lab | lab | 45 |
| 6 | `result_ready` | Result ready | lab | 5 |
| 7 | `doctor_review` | Doctor review | doctor | 15 |
| 8 | `summary_approved` | Next steps ready | doctor | 5 |

### Step rules

- Status is one of: `pending`, `in_progress`, `done`, `not_needed`.
- When a step is completed, the next needed step becomes `in_progress` and its timer starts.
- **Current step** = the first step that is not `done` or `not_needed`.
- **Delayed** = a step is `in_progress` and minutes elapsed is greater than expected minutes. Exactly equal is not delayed.
- **Missing** = a later step is `done` while an earlier needed step is not. Show "Update missing".
- Visits without tests: the doctor marks steps 3 to 7 `not_needed`.
- Completing a step out of order returns an error.
- Store who completed each step, their role and the time.

---

## 6. Who sees what

The **backend** removes hidden fields. Hiding them only on screen is not enough.

| Information | Reception | Nurse | Lab | Doctor |
|---|---|---|---|---|
| Name, age, date of birth, file number | Yes | Yes | Yes | Yes |
| Check-in time, steps, timers, delays | Yes | Yes | Yes | Yes |
| Phone | Yes | Yes | No | Yes |
| Reason for visit, allergies | No | Yes | No | Yes |
| Test name, urgency | No | Yes | Yes | Yes |
| Sample number | No | Yes | Yes | Yes |
| Result values | No | After doctor review | Yes | Yes |
| Doctor notes, unapproved draft | No | No | No | Yes |
| Approved front desk summary | Yes | Yes | No | Yes |
| Call log | Yes | Yes | Yes | Yes |

- The front desk view is the default, even when the receptionist is a nurse, because patients may see the screen.
- For the demo, a role switch sends the role to the backend. **This is not real security.** Say so in the README: real use needs staff logins.

---

## 7. Tech and folder structure

- Frontend: React with Vite
- Backend: Python 3.10+ with FastAPI
- Database: SQLite, one local file
- Optional AI: Claude API, called only from the backend
- Node: current LTS version

```
Patient-track-system/
  PLAN.md              P5
  README.md            P5
  LICENSE              P5
  .gitignore           P5
  .env.example         P4
  data/
    patients.json      P1
  backend/
    db.py              P1
    seed.py            P1
    main.py            P2
    rules.py           P2
    requirements.txt   P2
    tests/             P2
    summary.py         P4
  frontend/
    package.json       P3
    src/
      App.jsx          P3
      api.js           P3
      mocks/           P3
      reception/       P3
      staff/           P4
```

The database file is **not** committed. Everyone builds it from `patients.json`.

---

## 8. Shared contracts (do not change without telling the team)

### 8.1 Seed data: `data/patients.json`

Times are "minutes ago" so the demo always looks live.

```json
{
  "patients": [
    {
      "id": 1,
      "full_name": "Amina Wanjiru Otieno",
      "date_of_birth": "1991-04-12",
      "file_number": "F-0001",
      "phone": "0700 000 001",
      "checked_in_minutes_ago": 95,
      "reason_for_visit": "Fever (fictional)",
      "allergies": "None recorded",
      "test": {"name": "Full blood count", "urgency": "routine",
               "sample_number": "S-1001", "result": null},
      "doctor_notes": "Fictional note for demo.",
      "steps": [
        {"key": "registered", "status": "done", "started_minutes_ago": 95,
         "finished_minutes_ago": 92, "by": "Reception A", "role": "reception"},
        {"key": "in_lab", "status": "in_progress", "started_minutes_ago": 70}
      ],
      "summary": {"status": "pending", "next_step": "", "go_to": "",
                  "tell_patient": "", "help_needed": ""}
    }
  ]
}
```

The sample shows two steps only. Real records list all eight.

### 8.2 Database functions: `db.py` (P1 writes, P2 uses)

```python
def search_patients(query: str) -> list[dict]
def get_patient(patient_id: int) -> dict | None    # full record, unfiltered
def save_step(patient_id: int, step: dict) -> None
def add_call(patient_id: int, call: dict) -> None
def save_summary(patient_id: int, summary: dict) -> None
def all_patient_names() -> list[tuple[int, str]]
```

### 8.3 API (P2 writes, P3 and P4 use)

Every request sends header `X-Role: reception | nurse | lab | doctor`.
Staff name goes in the body as `by`.

| Method and path | Who | Body |
|---|---|---|
| `GET /api/patients?q=` | all | none |
| `GET /api/patients/{id}` | all | none |
| `POST /api/patients/{id}/steps/{key}/complete` | role in section 5 | `{"by": ""}` |
| `POST /api/patients/{id}/steps/{key}/not-needed` | doctor | `{"by": ""}` |
| `POST /api/patients/{id}/calls` | reception, nurse | `{"by": "", "step": "", "note": ""}` |
| `POST /api/patients/{id}/summary/draft` | doctor | `{"notes": "", "use_ai": false}` |
| `PUT /api/patients/{id}/summary` | doctor | four summary fields |
| `POST /api/patients/{id}/summary/approve` | doctor | `{"by": ""}` |

Errors: `403` wrong role, `404` not found, `409` out of order or already done. Body: `{"detail": "plain message"}`.

Editing an approved summary sets it back to pending. Approval completes step 8.

### 8.4 Search response

```json
[
  {"id": 1, "full_name": "Mohammed Ahmed", "age": 34,
   "date_of_birth": "1992-02-03", "file_number": "F-0007",
   "checked_in_at": "2026-11-29T00:05:00+03:00",
   "similar_names": [{"id": 8, "full_name": "Mohamed Ahmed", "file_number": "F-0008"}]}
]
```

### 8.5 Profile response (reception view)

```json
{
  "id": 1, "full_name": "Amina Wanjiru Otieno", "age": 35,
  "date_of_birth": "1991-04-12", "file_number": "F-0001",
  "phone": "0700 000 001",
  "checked_in_at": "2026-11-28T22:45:00+03:00",
  "current_step": "in_lab",
  "lab_extension": "204",
  "similar_names": [],
  "steps": [
    {"key": "in_lab", "label": "In lab", "status": "in_progress",
     "expected_minutes": 45, "actual_minutes": 70,
     "delayed": true, "missing": false, "by": null, "finished_at": null}
  ],
  "summary": {"status": "pending"},
  "calls": []
}
```

Other roles get the same shape plus only the extra fields allowed in section 6: `reason_for_visit`, `allergies`, `test`, `doctor_notes`, `summary.draft`.

### 8.6 Summary function: `summary.py` (P4 writes, P2 calls)

```python
def draft_summary(notes: str, use_ai: bool = False) -> dict
# returns: next_step, go_to, tell_patient, help_needed, source ("template" or "ai")
```

If AI fails, has no key or is off, return the template. Never auto-approve.

---

## 9. File ownership

You edit only the files marked with your number in section 7. Need a change in someone else's file? Ask them.

---

## 10. Individual tasks

### Shared prompt (paste this first, then your role prompt)

```
Read PLAN.md fully. I am working on my role only. Follow the contracts in
section 8 exactly. Edit only the files my role owns in section 7. Use fictional
data only. Never commit keys. Work in small steps, run the code after each step,
and tell me the commands to test it. Do not push or merge unless I ask.
Do not add features outside the plan.
```

### P1: Data and database

Tasks:
- [ ] `patients.json` with 30 fictional patients
- [ ] 3 lookalike name pairs
- [ ] 3 delayed visits (include one in lab, expected 45, actual 70)
- [ ] 2 visits with a missing update
- [ ] 2 completed visits still with summary pending (step 8 in progress)
- [ ] 5 fully completed visits with approved summaries
- [ ] 3 visits with no test needed
- [ ] The rest on time, spread across different steps
- [ ] `db.py` functions from 8.2
- [ ] `seed.py` that deletes and rebuilds the database (use it before recording)

Done when: `python backend/seed.py` runs twice with no error and shows 30 patients.

```
My role is P1. Create data/patients.json, backend/db.py and backend/seed.py
as described in sections 8.1, 8.2 and 10. Use only invented names and the
phone pattern 0700 000 XXX. Every patient needs all eight steps. Write a check
script output that counts each special case so I can confirm the numbers.
```

### P2: Backend

Tasks:
- [ ] FastAPI app and all endpoints in 8.3
- [ ] `rules.py`: current step, delayed, missing, order checks
- [ ] Role filter that builds each response from an allowed field list
- [ ] Similar name warning (Python `difflib`, ratio 0.85 or higher, ignoring case)
- [ ] Search by up to three name parts in any order, or file number
- [ ] Tests for delay rules, roles and wrong order
- [ ] Serve the built frontend from `frontend/dist`

Until P1 pushes, use a tiny temporary stub inside `tests/`.

Done when: tests pass and the reception response contains no clinical fields.

```
My role is P2. Build backend/main.py, backend/rules.py, requirements.txt and
tests following sections 5, 6 and 8. Filter by role using allow lists, so a new
field is hidden by default. Import db.py and summary.py using the signatures in
section 8. Write tests proving reception never receives reason_for_visit,
allergies, test, doctor_notes, results or an unapproved summary.
```

### P3: Front desk screen

First job: create the Vite React project and push it to `main` so P4 can start.

Tasks:
- [ ] Search box, results list, similar name warning
- [ ] Confirm identity step before opening a profile
- [ ] Roadmap timeline with status, expected and actual time
- [ ] Red delay flag with text "Delayed", amber "Update missing"
- [ ] Call lab panel: extension, note, save to log (no real dialling)
- [ ] Summary card or "Summary pending"
- [ ] Refresh every 15 seconds
- [ ] `api.js` with a switch between mock and real data

Done when: a new user finds a patient and answers "where is my result?" in under 15 seconds.

```
My role is P3. Set up Vite React in frontend/. Build the reception screens in
src/reception/ from sections 4, 5 and 8. Start with mock JSON matching 8.4 and
8.5, then switch to the real API through api.js. Design for a PC screen, large
readable text, and never rely on colour alone. Add a role switch in App.jsx
that loads components from src/staff/. Use system-safe local assets only, no
external fonts or CDNs, so it works offline.
```

### P4: Staff screens and summary

Tasks:
- [ ] Nurse, lab and doctor screens in `src/staff/`
- [ ] One-tap "Complete step" button, shown only to the allowed role
- [ ] Doctor marks "No test needed"
- [ ] Summary editor with four fields, Draft and Approve buttons
- [ ] `summary.py` with template default and optional Claude draft
- [ ] `.env.example` with `ANTHROPIC_API_KEY=`, `USE_AI=false`, `ANTHROPIC_MODEL=claude-haiku-5-5`

Done when: a doctor approves a summary and reception sees it within 15 seconds.

```
My role is P4. Build src/staff/ and backend/summary.py from sections 5, 6 and
8. The template draft must work with no internet. The optional AI draft uses
the Anthropic Python SDK, reads the key and model from environment variables,
times out after 10 seconds and falls back to the template. The AI must use only
facts in the doctor's notes, leave unknown fields empty, and exclude diagnosis,
test names and results. Show a warning that the doctor must check the draft.
Nothing is visible to reception until the doctor approves.
```

### P5: Monny (lead, QA, pitch)

Tasks:
- [ ] Create the repo and add four teammates (section 11)
- [ ] Merge branches at each checkpoint
- [ ] README: setup in five steps, offline use, demo role switch limits
- [ ] MIT license
- [ ] Run the test cases in section 13
- [ ] Ask hospital staff to confirm expected times and what reception may see
- [ ] Record and submit the video

```
My role is P5, project lead. Create README.md, LICENSE and a manual test
checklist from sections 12 to 15. When I ask you to merge, merge one branch at
a time into main, run the app and tests after each, and explain any conflict in
plain English before changing anything.
```

---

## 11. Git setup

### Lead only (once)

Needs Git, the GitHub CLI and a GitHub account. Put `PLAN.md` in a new folder named `Patient-track-system`. If the repo already exists, only add `PLAN.md`, commit and push.

Prompt for Claude Code on the lead's laptop:

```
Set up this folder as a public GitHub repo called Patient-track-system. Check that
git and gh are installed and tell me if I need to run gh auth login. Add a
.gitignore covering .env, *.key, *.db, node_modules/, dist/ and __pycache__/.
Commit PLAN.md and .gitignore on main, create and push branches data, backend,
frontend, staff and docs. Show me each command before running it.
```

Then on GitHub: **Settings, Collaborators, Add people**.

### Everyone

```
git clone <repo-url>
cd Patient-track-system
git switch <your-branch>
```

Save work every 30 to 45 minutes:

```
git add <your files>
git commit -m "Short clear message"
git pull --no-rebase origin main
git push
```

Then tell the lead. No force push. Never commit real data or API keys. If a key is pushed, revoke it in the console at once.

---

## 12. Timeline from now (Sunday)

| Time | Checkpoint |
|---|---|
| 12:30 AM | Check-in 2: show the skeleton (mock data is fine), or this plan and the repo |
| 12:45 AM | Repo cloned, React project on `main`, contracts accepted |
| 1:45 AM | Merge 1: seed data, search, profile, roadmap |
| 2:45 AM | Merge 2: real API connected, step buttons work |
| 3:00 AM | Coffee. Delay flags and role views working |
| 3:30 AM | Merge 3: summary draft and approval |
| 4:15 AM | Feature freeze. Bug fixes only |
| 4:25 AM | Reseed, rehearse, record |
| 4:50 AM | Submit repo and video |
| 5:00 AM | Hard deadline |
| 6:15 AM | Finals with hospital panel |

### If we fall behind, cut in this order

1. AI drafting (keep templates)
2. Separate nurse screen
3. Auto refresh (use a button)
4. "Update missing" flag

**Never cut:** search, verification, roadmap, delay flag, server privacy filter, doctor approval.

---

## 13. Test cases

| # | Test | Expected |
|---|---|---|
| 1 | Search "Mohamed Ahmed" | Warning shows the lookalike |
| 2 | Search by file number | Exactly one patient |
| 3 | Search an unknown name | "No patient found" |
| 4 | Names typed in a different order | Same patient found |
| 5 | In lab 70 min, expected 45 | Red, "Delayed" |
| 6 | Step with a missing earlier update | "Update missing" |
| 7 | Reception profile raw response | No clinical fields |
| 8 | Reception tries to approve | 403 |
| 9 | Lab completes a step out of order | 409 |
| 10 | Draft saved but not approved | Reception sees "Summary pending" |
| 11 | Doctor approves | Reception sees four summary fields |
| 12 | Internet off | App still works |
| 13 | Fresh laptop, README only | App starts |

---

## 14. Run the app (put this in README)

```
pip install -r backend/requirements.txt
cd frontend && npm install && npm run build && cd ..
python backend/seed.py
uvicorn main:app --app-dir backend
```

Open `http://localhost:8000`. Installing packages needs internet once. Running does not.

---

## 15. Video script (2 minutes)

| Seconds | Show | Say |
|---|---|---|
| 0-15 | Patient at desk | "Where are my results? Today reception may not know." |
| 15-35 | Search and verify | "Find the right patient, with a lookalike warning." |
| 35-65 | Roadmap, red flag | "Expected 45 minutes, now 70." |
| 65-80 | Call lab and log | "Follow up without leaving the desk." |
| 80-105 | Doctor approves, reception sees it | "Staff decide. Claude only drafts." |
| 105-115 | Role switch | "Reception never receives clinical detail." |
| 115-120 | Close | "Open source, offline, built for the hospital." |

Only claim what works in the recording. If AI drafting was cut, say "templates" and remove the Claude line.

---

## 16. Definition of done

- [ ] Search finds the right patient and warns on lookalikes
- [ ] Roadmap shows live status and delays
- [ ] Reception response hides clinical detail
- [ ] Summary appears only after doctor approval
- [ ] Works with internet off
- [ ] README setup works on a clean laptop
- [ ] Repo and video submitted before 5:00 AM

---

# Part 2: Detailed specification

## A. Screens

### A1. Top bar (all screens)
App name, current view (Reception by default), staff name box, role switch, label "DEMO: fictional data".

### A2. Search

```
+--------------------------------------------------+
|  Patient Track System       View: Reception  [v] |
|  [ Name or file number...              ] Search  |
+--------------------------------------------------+
|  Mohammed Ahmed   34 yrs  DOB 03 Feb 1992        |
|  F-0007           Checked in 00:05    [Select]   |
|  ! Similar name: Mohamed Ahmed (F-0008)          |
+--------------------------------------------------+
```
Cursor starts in the search box. Enter runs the search. Search needs at least 2 characters.

### A3. Verify identity
Popup: "Confirm with the patient: date of birth and check-in time." Buttons: **Yes, open profile** and **Back**. If there is a similar name, repeat the warning here.

### A4. Patient profile (reception)

```
Amina Wanjiru Otieno   35 yrs   F-0001
Now: In lab                    [DELAYED]

 done     Registered        3 of 5 min
 done     With doctor      12 of 15 min
 done     Lab test ordered  2 of 5 min
 done     Sample taken      8 of 10 min
 LATE     In lab           70 of 45 min  [Call lab]
 waiting  Result ready
 waiting  Doctor review
 waiting  Next steps ready

Next steps: Summary pending
Call log: none
```

### A5. Call lab panel
Shows "Lab extension 204 (demo)", a note box, quick notes ("Still processing", "Ready soon", "No answer", "Sample needs repeating") and **Save call**. Each entry shows time, staff name and note. Logging a call does not change any step.

### A6. Summary card

| Field | Example | Limit |
|---|---|---|
| What happens next | Return to the doctor after your result | 140 characters |
| Where to go | Room 3 | 60 characters |
| What to tell the patient | We will call your name when the doctor is ready | 200 characters |
| Help needed | Wheelchair | 60 characters |

Shows approver and time. Next step and what to tell the patient are required for approval.

### A7. Nurse view
Reception screen plus reason for visit, allergies, test name, urgency and sample number. Button **Mark sample taken** when that is the current step.

### A8. Lab view
Search, then test name, urgency, sample number and roadmap. One button for the current lab step.

### A9. Doctor view
Search, then full profile, notes box, **Draft summary**, four editable fields, **Save** and **Approve**. Staff never start a step by hand: the next step starts by itself. A **No test needed** button appears at "Lab test ordered".

---

## B. Look and words

| State | Colour | Text label |
|---|---|---|
| Done | Green | Done |
| In progress, on time | Blue | In progress |
| Delayed | Red | Delayed |
| Update missing | Amber | Update missing |
| Waiting | Grey | Waiting |
| Not needed | Light grey | Not needed |

- Colour is always paired with a text label.
- Body text 16 px or larger. System fonts, so it works offline.
- Works at 1366 x 768.
- Plain words. No codes on screen.

---

## C. Messages for empty and error states

| Situation | Message |
|---|---|
| No match | No patient found. Check the spelling or file number. |
| Server unreachable | Cannot connect. The information shown may be old. |
| Wrong role | Your role cannot do this step. |
| Step already updated | Someone already updated this step. Screen refreshed. |
| Summary not approved | Summary pending. |
| AI draft failed | Template used. Please check before approving. |

---

## D. Edge rules
- Only the current step can be completed. The lab or doctor completes the step their role allows.
- `not-needed` on `test_ordered` marks steps 3 to 7 as not needed and starts step 8.
- If an update is missing, completing that step moves to the next step not yet done.
- Step 8 is completed only by approving the summary.
- When all steps are done or not needed, `current_step` is empty and the screen says "Visit complete".
- Finished steps keep their actual time. Late finished steps are not shown as currently delayed.
- Results come from seed data. The app does not enter or edit results.
- Timers use the server clock.
- Timers keep running, so run `seed.py` again before recording and before finals.

---

## E. Data dictionary

| Table | Fields |
|---|---|
| patients | id, full_name, date_of_birth, file_number (unique), phone, checked_in_at, reason_for_visit, allergies, doctor_notes |
| tests | patient_id, name, urgency, sample_number, result |
| steps | patient_id, key, status, started_at, finished_at, by, role |
| calls | id, patient_id, step, note, by, at |
| summaries | patient_id, status, draft, next_step, go_to, tell_patient, help_needed, approved_by, approved_at |

Expected minutes and labels live in `rules.py`, in one place, so the hospital can change them.

---

## F. API examples

Log a call:
```json
{"by": "Reception A", "step": "in_lab", "note": "Ready soon"}
```

Request a draft:
```json
{"notes": "Return to Room 3 after result. Needs wheelchair.", "use_ai": false}
```

Draft reply (also saved as the pending draft):
```json
{"next_step": "Return to the doctor after your result", "go_to": "Room 3",
 "tell_patient": "We will call you when the doctor is ready",
 "help_needed": "Wheelchair", "source": "template"}
```

The template starts with standard wording and empty fields where it cannot know the answer. The doctor edits it.

---

## G. Privacy and safety
- All names and records are invented.
- Reception receives only allowed fields from the server.
- Test names are hidden from reception because they can reveal a condition.
- Nothing is merged or decided by the tool.
- AI is off by default. If on, notes are sent to the Claude API, so use fictional notes only.
- Not ready for real patients: it needs logins, access logs, encryption, backups and a data protection review.

---

## H. Proving task improvement
Do this with a teammate acting as receptionist. Time both and report only measured numbers.

| Task | Manual simulation (seconds) | App (seconds) |
|---|---|---|
| Find where a result is | ______ | ______ |
| Spot a late test | ______ | ______ |
| Explain the next step | ______ | ______ |

Say clearly that the manual version was simulated.

---

## I. Likely judge questions

| Question | Answer |
|---|---|
| Who updates the system? | Whoever does the step, with one tap |
| What if staff forget? | Late and missing updates are visible. Adoption still needs testing |
| Can reception see results? | No, the server never sends them |
| Does it need internet? | No, after installation. AI drafting is optional |
| What does it cost? | One ordinary PC and free open source tools. Optional AI has API costs |
| Can it connect to our systems? | Not yet. We need to learn what you use |

---

## J. Questions for hospital staff
1. What happens today when a patient asks for a result?
2. Which steps and waiting times are correct?
3. What should reception never see?
4. Who would update each step in practice?
5. What systems do the lab and records teams use?

## K. After tonight
Staff logins, links to hospital systems, access logs, Kiswahili screens, editable waiting times and a reviewed deployment.

## L. Words used

| Word | Meaning |
|---|---|
| Repo | The shared project folder on GitHub |
| Branch | Your own safe copy of the work |
| Merge | Bringing branches together |
| API | How the screens talk to the server |
| Seed | Filling the database with demo data |
