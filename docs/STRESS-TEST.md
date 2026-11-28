# Stress test and improvement plan

Written on build night for the Patient Track System team. The five viewpoints below were argued by one AI reviewer (Claude), not by five independent people, and nobody at the hospital has been interviewed.

## Verdict: RESHAPE (medium confidence)

**Build it as a front desk visibility layer, not as a second system of record.** The problem is believable and the prototype works. It only survives in a real hospital if staff do not have to type the same event twice.

| Viewpoint | Score | Sharpest point |
|---|---|---|
| Red team | 3/10 | If the lab forgets to tap "done", reception gives a wrong answer with confidence |
| Upside | 7/10 | One screen that tells the desk who is late, before the patient asks |
| First principles | 6/10 | The logic holds only while recorded times are true |
| Evidence | 4/10 | Hospital software in Kenya already advertises queues and result alerts |
| Hospital buyer | 5/10 | "Does it work with what we use now, and who is responsible for the data?" |

**Biggest risk:** staff do not update steps. **Biggest upside:** fewer walks to the lab and a clear answer at the desk.

## What the evidence says

- **The hospital.** Guru Nanak Ramgarhia Sikh Hospital is a Level 4 hospital in Pangani on Murang'a Road, a subsidiary of the East African Ramgarhia Board, open 24 hours, with a laboratory, casualty, radiology, pharmacy and outpatient clinics ([official site](https://gurunanakhospital.co.ke/), [about](https://gurunanakhospital.co.ke/about)). The pages read mention no patient portal, online results or named hospital software. That does not mean they have none.
- **Results can be slow to reach people.** A time study at a Western Kenya referral hospital measured about 21.5 hours from order to clinician for inpatient tests, with printing and dispatch the largest bottleneck ([PLOS ONE, 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7141613/)). It is a different hospital and inpatient care, so it supports the problem without proving it here.
- **Manual tracking boards often fail.** Staff in a studied electronic journey board rollout kept using whiteboards ([study](https://pubmed.ncbi.nlm.nih.gov/29673599/)). A patient tracking report found fields not updated automatically tended to be unreliable ([CHCF](https://www.chcf.org/wp-content/uploads/2017/12/PDF-UsingPatientTrackingToolsInHospitals.pdf)).
- **There are existing products.** Vendors such as [A1 Health](https://a1health.co.ke/) and [DawaSmart](https://hmis.dawasmart.app/) advertise patient flow and lab result features. These are vendor claims that we have not tested.
- **Legal duties.** Health data in Kenya falls under the Data Protection Act 2019, with registration with the data protection office expected of health sector handlers ([ODPC guidance](https://www.odpc.go.ke/wp-content/uploads/2024/02/ODPC-Guidance-Note-on-Processing-of-Health-Data.pdf)) and the [Digital Health Act 2023](https://new.kenyalaw.org/akn/ke/act/2023/15/eng@2023-11-24). Get proper advice before any real data.

## Can the hospital use it today?

**No.** It is a working demo. These block real use:

| Blocker | Why it matters | Fix |
|---|---|---|
| No logins | Anyone can pick the doctor role | Staff accounts, server sessions, access log |
| Manual updates only | Double entry will be dropped | Read events from the hospital system or lab system; one scan where none exists |
| No backup or encryption | One PC failure loses the day | Encrypted disk, scheduled backup, restore drill |
| Unconfirmed workflow | Steps and times are guesses | Shadow the desk and lab |
| Data protection | Legal duty | Registration, impact assessment, named owner |

## Test before building more (48 hours)

1. Sit at the desk for two hours. Count "where are my results" questions and time each answer.
2. Ask which hospital and lab software they use, and what reception can already see.
3. Have the lab note the time for each step on paper for 20 patients.

**Stop or change direction if:** fewer than about five such questions a day, reception can already see live status, or fewer than 8 in 10 steps get recorded. These thresholds are our starting assumptions.

## Improvement plan

### Tonight, for the demo
1. Hospital look: its blue and yellow, its fonts bundled for offline use, address and hours. No logo or photos until the hospital agrees.
2. **Desk board:** who is late or missing an update, before anyone asks. Initials and file numbers only, because patients may see the screen.
3. **"Say to the patient"** line built from recorded steps and approved text only.
4. A cleaner profile and map that fit a desk PC.

### Pilot, about 2 to 4 weeks (only if the 48-hour test passes)
1. One lane: outpatient laboratory.
2. Logins and access log. Remove the role switch.
3. Import step times from existing software, or scan the file number at the sample desk and lab.
4. Escalation: if a message gets no reply in 10 minutes, tell the lab lead.
5. Kiswahili patient wording written and checked by staff.
6. Measure answer time and missed updates against the manual baseline.

### Later
Casualty and radiology lanes, patient text messages with consent, daily delay report for managers.

## What to say to judges

Say: "A working prototype that shows reception where a visit stands, what is late and what to say." Do not say it is used by, approved by or connected to the hospital, that it tracks a patient's location, or that it is ready for real patient data.
