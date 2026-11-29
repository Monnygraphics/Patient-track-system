# Why this works, and how to convince the hospital

For the Patient Track System team. Claude Impact Lab: Health, Nairobi. Track 2, Front desk and outreach, "Where's my result?": "Reception needs the test's latest step, and a flag if it's old or missing."

## The one line

**When a patient asks "where are my results?", reception answers from one screen instead of walking to find out.**

## Why we picked this one

The hospital shared the problems it is facing. We chose one and built it properly, instead of touching several and finishing none. It is also one we can show working from start to finish: a patient asks, reception searches, the lab replies, the doctor approves, the patient is told.

## Ten reasons it works

| # | Reason | Show it by |
|---|---|---|
| 1 | It starts from the hospital's own problem | Saying the problem in their words first |
| 2 | One search gives the stage, the time taken and what to say | Searching a late patient |
| 3 | The desk sees delays before anyone complains | Opening the board: late visits are at the top |
| 4 | Reception gets a ready sentence, so patients hear a consistent answer | Reading "Say to the patient" |
| 5 | Asking the lab takes two taps and leaves a record | Sending a notification and replying as the lab |
| 6 | Reception never receives results, reasons for visit or doctor notes | Comparing the reception and doctor views |
| 7 | Staff decide. Nothing reaches reception until a doctor approves it | Drafting, then approving a summary |
| 8 | It admits when information is incomplete | Showing "Update missing" |
| 9 | It runs on one ordinary PC without internet, using free software | Turning Wi-Fi off on the local version |
| 10 | The hospital can change steps, rooms and waiting times in one settings file | Opening `hospital.json` |

## Who gains

| Person | Today (to confirm with them) | With the system |
|---|---|---|
| Patient | Waits without knowing | Hears where the visit stands |
| Reception | Calls or walks to find out | Searches, reads, notifies |
| Lab | Gets interrupted | Gets a short message and taps a reply |
| Doctor | Is asked what comes next | Approves a summary once |
| Manager | Hears about delays afterwards | Can see them as they happen |

## How to convince them

**1. Ask before you show.** "How often does someone ask where their results are? What do you do then?" Use their answer in the demo.

**2. Show, in two minutes.** Board, search, delay, notify, lab reply, doctor approval, reception reads it.

**3. Measure in front of them.** Time the same question done their way and ours. Report only what you timed, and say if their way was acted out.

| Task | Their way (seconds) | Our way (seconds) |
|---|---|---|
| Find where a result is | ______ | ______ |
| Spot a late test | ______ | ______ |
| Explain the next step | ______ | ______ |

**4. Ask for something small.** A two week trial in the outpatient lab only, with made-up or properly approved data, one reception desk and one lab bench.

**5. Agree how to judge it.**

| Measure | Continue if |
|---|---|
| Steps recorded on time | At least 8 in 10 |
| Time to answer at the desk | Clearly faster than today |
| Staff view after two weeks | Reception and lab both want to keep it |

If it fails these, we stop or change it. Saying this out loud builds trust. The targets are our starting proposal, to agree with the hospital.

## Hard questions, honest answers

| They ask | You answer |
|---|---|
| Who updates it? | Whoever does the step, with one tap. If nobody does, the screen shows late or missing. Getting this habit is the main thing the trial tests |
| We already have software | Good. Show us what reception sees in it. Our aim is to read step times from it, so nobody types twice |
| Is patient data safe? | The server only sends each role what it is allowed to see. Before real data we must add logins, access records, encryption, backups and a data protection review |
| What does it cost? | The software is open source. A trial needs one PC and staff time. Joining it to existing systems is extra work we have not estimated |
| What if the internet fails? | The local version keeps working |
| What if it is wrong? | It shows only what staff recorded. Reception can still phone the lab |
| Is it an AI deciding things? | No. Rules show the status. Summaries come from templates and a doctor approves them |

## The ask, word for word

"Give us two weeks at one desk and one lab bench. We will measure how long answers take now and with the system. If it does not help your staff, you lose nothing but the time, and we will tell you why."

## Do not claim

- That the hospital uses or has approved it.
- That it is ready for real patient records.
- That it follows a patient's physical location.
- Any time saving you have not measured.
