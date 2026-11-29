# Patient Track System

"Where are my results?" Reception searches once and sees where the patient is, what is late and what to tell them.

A hackathon prototype made with Guru Nanak Ramgarhia Sikh Hospital in mind. It is **not** approved by or connected to the hospital. **All data is fictional.**

**[Slides, how-to video and links](docs/LINKS.md)**

## Online demo

<https://gnh-track.vercel.app>

Fictional data only. Anyone with the link can use it, so never type real details. The online copy keeps its data in temporary storage: changes can disappear at any time, and the local app below is the dependable one for a recording.

## Set up (internet needed once)

You need Python 3.10 or newer and the current Node.js LTS. Run these from the project folder.

1. `pip install -r backend/requirements.txt`
2. `cd frontend && npm install && npm run build && cd ..`
3. `python backend/seed.py`
4. `python -m uvicorn main:app --app-dir backend`
5. Open <http://localhost:8000>

After step 2, the app runs with the internet off.

Run `python backend/seed.py` again before a demo or recording. Timers keep running, so on-time patients turn "Delayed".

## What it does

- **Sign in:** every person has an account. An administrator adds, edits, suspends, deletes and resets users, and sees account activity. Each role gets its own screens, and the server refuses everything else.
- **First run:** starting accounts are made with random passwords in `backend/demo-logins.txt` (never committed).
- **Menu:** Home, Patients, Register, Messages, Reports, Account and Help, depending on your role. Administrators get Users, Activity, Settings and Account.
- **Register:** reception or a nurse starts a new visit, with a warning when the name looks like an existing one.
- **Settings:** your name, larger text, rooms, waiting times, quick messages and reloading the starting patients.
- **Desk board:** delayed visits first, then missing updates. Initials and file numbers only, because patients may see the screen.
- **Say to the patient:** a plain sentence built from recorded steps and doctor-approved text.
- Search by up to three names or a file number, with similar name warnings.
- Reception confirms identity, then sees a live map and step list. Late steps turn red.
- **Notify:** reception or a nurse sends a message to the lab or doctor, who replies with one tap. The desk phone still works for calls.
- Staff mark their own steps done. A doctor drafts a summary from a template, edits it and approves it.
- Reception sees "Summary pending" until a doctor approves.

## Privacy and limits

- The server builds each response from an allow list for the role. Reception never receives reason for visit, allergies, test details, results, doctor notes or drafts.
- Replies from the lab and doctor come from a fixed list, so results cannot be typed into them.
- Messages typed by reception or nurses are free text. Do not put clinical detail in them.
- Sign in uses salted password hashes, lockout after five wrong tries and sessions that end after eight hours. Real use still needs HTTPS, backups, encryption and a data protection review.
- The map is a made-up floor plan. A patient's position follows the steps staff record. Nothing tracks the patient.
- Waiting times, room names and the lab extension are demo values. Change them in `hospital.json`.
- AI drafting is not built. Summaries use templates.
- `data/supabase-schema.sql` and `data/dummy/` are spare database files. This app does not use them.

## Is it ready for a hospital?

Not yet. Read [docs/STRESS-TEST.md](docs/STRESS-TEST.md) for the verdict, evidence, blockers and plan.

## Tests

`python -m pytest backend/tests`

| # | Check | How |
|---|---|---|
| 1 | "Mohamed Ahmed" warns about the lookalike | Automated |
| 2-4 | File number, unknown name, names in any order | Automated |
| 5 | In lab 70 of 45 minutes shows "Delayed" | Automated |
| 6 | "Update missing" (F-0005, F-0016) | Automated |
| 7 | Reception response has no clinical fields | Automated |
| 8-9 | Wrong role 403, out of order 409 | Automated |
| 10-11 | Draft stays hidden, approval shows four fields | Automated |
| 12 | Internet off, app still works | Check by hand |
| 13 | Fresh laptop, README only | Check by hand |

## Licence

MIT. See `LICENSE`.
