PRAGMA foreign_keys = ON;

CREATE TABLE patients (
  id               INTEGER PRIMARY KEY,
  full_name        TEXT NOT NULL,
  date_of_birth    TEXT NOT NULL CHECK (date_of_birth GLOB '????-??-??'),
  file_number      TEXT NOT NULL UNIQUE,
  phone            TEXT NOT NULL CHECK (phone GLOB '0700 000 [0-9][0-9][0-9]'),
  checked_in_at    TEXT NOT NULL,
  reason_for_visit TEXT,
  allergies        TEXT,
  doctor_notes     TEXT
);

CREATE TABLE tests (
  patient_id    INTEGER PRIMARY KEY REFERENCES patients(id) ON DELETE CASCADE,
  name          TEXT NOT NULL,
  urgency       TEXT NOT NULL CHECK (urgency IN ('routine', 'urgent')),
  sample_number TEXT UNIQUE,
  result        TEXT
);

CREATE TABLE steps (
  patient_id  INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
  key         TEXT NOT NULL CHECK (key IN ('registered', 'with_doctor',
                'test_ordered', 'sample_taken', 'in_lab', 'result_ready',
                'doctor_review', 'summary_approved')),
  status      TEXT NOT NULL DEFAULT 'pending' CHECK (status IN
                ('pending', 'in_progress', 'done', 'not_needed')),
  started_at  TEXT,
  finished_at TEXT,
  "by"        TEXT,
  role        TEXT CHECK (role IN ('reception', 'nurse', 'lab', 'doctor')),
  PRIMARY KEY (patient_id, key)
);

CREATE TABLE calls (
  id         INTEGER PRIMARY KEY,
  patient_id INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
  step       TEXT NOT NULL,
  note       TEXT NOT NULL,
  "by"       TEXT NOT NULL,
  at         TEXT NOT NULL
);

CREATE TABLE summaries (
  patient_id   INTEGER PRIMARY KEY REFERENCES patients(id) ON DELETE CASCADE,
  status       TEXT NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'approved')),
  draft        TEXT,
  next_step    TEXT NOT NULL DEFAULT '' CHECK (length(next_step) <= 140),
  go_to        TEXT NOT NULL DEFAULT '' CHECK (length(go_to) <= 60),
  tell_patient TEXT NOT NULL DEFAULT '' CHECK (length(tell_patient) <= 200),
  help_needed  TEXT NOT NULL DEFAULT '' CHECK (length(help_needed) <= 60),
  approved_by  TEXT,
  approved_at  TEXT,
  CHECK (status = 'pending' OR (next_step != '' AND tell_patient != ''
         AND approved_by IS NOT NULL AND approved_at IS NOT NULL))
);

CREATE INDEX idx_patients_name ON patients (full_name COLLATE NOCASE);
CREATE INDEX idx_calls_patient ON calls (patient_id, at);
