# Patient Track System: app logic tree

For the team. The interactive version is `docs/app-logic.html`.

```text
The problem we picked
├── Claude Impact Lab: Health, Nairobi: with Guru Nanak Ramgarhia Sikh Hospital
├── Track 2, Front desk and outreach: "Where's my result?"
│   ├── The brief: Reception needs the test's latest step, and a flag if it is old or missing
│   ├── Latest step: visit map, step list and desk board
│   ├── Old: "Delayed" when a step runs past its expected time
│   └── Missing: "Update missing" when a later step is done before an earlier one
├── Borrowed from the flagship problem
│   ├── Lookalike names: warning shown, staff confirm identity, records are never merged
│   └── Closed network: the local version runs with the internet off
└── Rules from the brief
    ├── Fictional data only
    ├── Open source, donated to the hospital: MIT licence
    └── Staff decide, not the tool: a doctor approves every summary

A visit, step by step
├── 1 Registered: reception, 5 min
├── 2 With doctor: doctor, 15 min
├── 3 Lab test ordered: doctor, 5 min
│   └── No test needed: doctor only, skips steps 3 to 7 and starts step 8
├── 4 Sample taken: nurse or lab, 10 min
├── 5 In lab: lab, 45 min
├── 6 Result ready: lab, 5 min
├── 7 Doctor review: doctor, 15 min
└── 8 Next steps ready: finished only by the doctor approving the summary

What each person does
├── Everyone
│   ├── Opens a view: Reception, Nurse, Lab or Doctor
│   ├── Searches: up to three names in any order, or a file number
│   └── Uses the board: late visits first; initials and file numbers only
├── Reception
│   └── Search or tap a visit
│       └── Confirm identity: name, date of birth, file number, check-in time
│           └── Patient screen
│               ├── Say to the patient: ready sentence
│               ├── Visit map and steps: refreshes every 5 seconds
│               ├── Notify: sends a message to the lab or doctor
│               └── Approved summary: or "Summary pending"
├── Nurse
│   ├── Own queue: sample to be taken
│   ├── Confirm identity, then patient screen
│   ├── Sees care details: reason, allergies, test, sample number
│   ├── Marks "Sample taken"
│   └── Can notify the lab or doctor
├── Lab
│   ├── Own queue: sample taken, in lab, result ready
│   ├── Messages waiting: one tap reply from a fixed list
│   └── Marks lab steps done
└── Doctor
    ├── Own queue: with doctor, test ordered, review, next steps
    ├── Marks doctor steps done, or "No test needed"
    └── Summary
        ├── Draft: template from notes, never copies the notes
        ├── Edit and save: stays hidden from reception
        ├── Approve: needs steps 1 to 7 finished, what happens next and what to tell the patient
        └── Edit after approval: goes back to pending until approved again

Rules the server applies
├── Current step: the first step not done and not marked not needed
├── Delayed: in progress and minutes passed are more than expected (equal is not late)
├── Update missing: an unfinished step has a later step already done
├── Completing a step
│   ├── Wrong role: refused (403)
│   ├── Not the current step, or already done: refused (409)
│   └── Accepted: records who, role and time, then the next step's timer starts
├── Who gets a notification
│   ├── Registered: nobody
│   ├── Sample taken, In lab, Result ready: the lab
│   ├── All doctor steps: the doctor
│   └── Reply: only that team, once, from the fixed list
├── Say to the patient
│   ├── Visit complete: the approved sentence from the doctor
│   ├── Update missing: "Let me confirm where your visit has reached."
│   ├── Otherwise: a plain sentence for the current step
│   │   ├── Late: adds "This is taking longer than usual."
│   │   ├── Lab replied "Ready soon" or "Still processing": repeats that
│   │   └── Asked, no reply yet: "We have asked for an update."
│   └── Never includes results, diagnosis or test names
└── Similar names: spelling match of 85 percent or more

Who sees what
├── Reception: name, age, birth date, file number, phone, times, steps, messages, approved summary
├── Nurse: reception items, plus reason, allergies, test, sample; result only after doctor review
├── Lab: no phone and no summary; test, urgency, sample, result
├── Doctor: everything, including private notes and the unapproved draft
├── Desk board: initials, file number, step and minutes only
└── Important limit: the role switch is not a login

Data tree
└── patients: one row per person
    ├── id, full name, date of birth, file number, phone, check-in time
    ├── reason for visit, allergies, doctor notes
    ├── tests: none or one
    │   └── name, urgency, sample number, result
    ├── steps: exactly eight
    │   ├── step, status (pending, in progress, done, not needed)
    │   └── started, finished, who, role
    ├── messages: any number
    │   ├── step, to which team, note, who sent, when
    │   └── reply, who replied, when
    └── summaries: one
        ├── status (pending or approved), unapproved draft
        ├── what happens next, where to go, what to tell the patient, help needed
        └── approved by, when

How the pieces connect
├── Screens: React, folder frontend/src
│   ├── App.jsx: views and navigation
│   ├── reception/: Search, Board, Profile, Tracker, Messages
│   └── staff/: Inbox, DoctorSummary
├── Server: Python FastAPI, folder backend
│   ├── main.py: the requests below
│   │   ├── GET /api/settings, /api/board, /api/patients, /api/patients/{id}, /api/messages
│   │   ├── POST steps/{step}/complete and steps/{step}/not-needed
│   │   ├── POST patient messages and message reply
│   │   └── POST summary/draft and summary/approve, PUT summary
│   ├── rules.py: delays, order, privacy, patient sentence
│   ├── summary.py: draft template
│   ├── db.py: SQLite storage
│   ├── seed.py: loads the patients
│   └── tests/: automated checks
├── Settings: hospital.json holds steps, rooms, waiting times, quick messages
├── Test data: data/patients.json, 30 made-up patients
└── Where it runs
    ├── On one PC: SQLite file, works offline, use this for the recording
    └── Online: gnh-track.vercel.app, data resets when the server restarts

Judging, out of 100
├── Task improvement: one search answers "where is my result"
├── Accuracy: right patient, right step, late and missing flags, tests
├── Privacy and staff review: server hides clinical data, doctor approval
├── Usability: phone and desk screens, colour always with words
├── Cost and upkeep: free software on one ordinary PC
└── Hand in: repository and 2 minute video by 5:00 AM
```
