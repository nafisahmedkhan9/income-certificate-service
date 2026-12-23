-- SevaSetu AI: reference SQLite schema (design contract for Phase 1).
-- Once Phase 1 lands, Alembic migrations are the source of truth and must match this file.
-- Timestamps: UTC, ISO-8601 text. Money: whole rupees (INTEGER). Status values are language-independent.
-- Per connection: PRAGMA foreign_keys=ON; busy_timeout=5000. Per database: journal_mode=WAL.

CREATE TABLE users (
  id            INTEGER PRIMARY KEY,
  name          TEXT NOT NULL,
  name_mr       TEXT,
  email         TEXT NOT NULL COLLATE NOCASE UNIQUE,
  password_hash TEXT NOT NULL,
  role          TEXT NOT NULL CHECK (role IN ('clerk','reviewer','officer')),
  is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
  created_at    TEXT NOT NULL
);

CREATE TABLE applications (
  id                   INTEGER PRIMARY KEY,
  reference_number     TEXT NOT NULL UNIQUE,
  applicant_name       TEXT NOT NULL,
  applicant_address    TEXT NOT NULL,
  village              TEXT NOT NULL,
  taluka               TEXT NOT NULL,
  district             TEXT NOT NULL,
  income_year          TEXT NOT NULL CHECK (income_year GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]'),
  annual_family_income INTEGER NOT NULL CHECK (annual_family_income >= 0),
  family_size          INTEGER NOT NULL CHECK (family_size >= 1),
  purpose              TEXT NOT NULL CHECK (purpose IN
                         ('education','scholarship','medical','government_scheme','other')),
  purpose_details      TEXT,
  applicant_category   TEXT NOT NULL CHECK (applicant_category IN
                         ('salaried','pensioner','landowner','self_employed','daily_wage','other')),
  applicant_is_minor   INTEGER NOT NULL DEFAULT 0 CHECK (applicant_is_minor IN (0,1)),
  payment_reference    TEXT,
  -- 'resubmitted' is absent on purpose: it occurs only in workflow_events.
  status               TEXT NOT NULL CHECK (status IN
                         ('submitted','clerk_review','reviewer_review','final_review',
                          'returned','approved','rejected')),
  version              INTEGER NOT NULL DEFAULT 1,
  submitted_at         TEXT NOT NULL,
  due_at               TEXT NOT NULL,
  decided_at           TEXT,
  created_at           TEXT NOT NULL,
  updated_at           TEXT NOT NULL,
  CHECK ((status IN ('approved','rejected')) = (decided_at IS NOT NULL))
);
CREATE INDEX ix_applications_status_due ON applications(status, due_at);
CREATE INDEX ix_applications_due        ON applications(due_at);
CREATE INDEX ix_applications_submitted  ON applications(submitted_at);
CREATE INDEX ix_applications_place      ON applications(taluka, village);

CREATE TABLE family_members (
  id             INTEGER PRIMARY KEY,
  application_id INTEGER NOT NULL REFERENCES applications(id) ON DELETE RESTRICT,
  name           TEXT NOT NULL,
  relationship   TEXT NOT NULL CHECK (relationship IN
                   ('self','spouse','father','mother','son','daughter','brother','sister','other')),
  occupation     TEXT,
  annual_income  INTEGER NOT NULL DEFAULT 0 CHECK (annual_income >= 0),
  income_source  TEXT
);
CREATE INDEX ix_family_members_application ON family_members(application_id);

-- A row with stored_name NULL is a checklist slot for which nothing has been uploaded.
CREATE TABLE documents (
  id                  INTEGER PRIMARY KEY,
  application_id      INTEGER NOT NULL REFERENCES applications(id) ON DELETE RESTRICT,
  category            TEXT NOT NULL CHECK (category IN
                        ('identity_proof','address_proof','income_proof','age_proof',
                         'self_declaration','additional')),
  document_type       TEXT,
  file_name           TEXT,
  stored_name         TEXT UNIQUE,
  mime_type           TEXT,
  size_bytes          INTEGER,
  is_current          INTEGER NOT NULL DEFAULT 1 CHECK (is_current IN (0,1)),
  verification_status TEXT NOT NULL DEFAULT 'pending' CHECK (verification_status IN
                        ('pending','verified','invalid','requires_clarification','not_applicable')),
  remarks             TEXT,
  uploaded_by         INTEGER REFERENCES users(id) ON DELETE RESTRICT,
  uploaded_at         TEXT,
  verified_by         INTEGER REFERENCES users(id) ON DELETE RESTRICT,
  verified_at         TEXT,
  created_at          TEXT NOT NULL,
  CHECK ((stored_name IS NULL) = (file_name IS NULL)),
  CHECK (stored_name IS NULL OR (document_type IS NOT NULL AND uploaded_at IS NOT NULL)),
  CHECK (verification_status <> 'verified' OR stored_name IS NOT NULL),
  CHECK (verification_status = 'pending' OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)),
  CHECK (verification_status NOT IN ('invalid','requires_clarification','not_applicable')
         OR length(trim(coalesce(remarks,''))) > 0)
);
CREATE INDEX ix_documents_application ON documents(application_id, is_current);

CREATE TABLE application_assignments (
  id             INTEGER PRIMARY KEY,
  application_id INTEGER NOT NULL REFERENCES applications(id) ON DELETE RESTRICT,
  assigned_to    INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  assigned_by    INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  assigned_at    TEXT NOT NULL,
  ended_at       TEXT,
  is_active      INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
  CHECK ((is_active = 1) = (ended_at IS NULL))
);
CREATE UNIQUE INDEX ux_assignments_one_active ON application_assignments(application_id) WHERE is_active = 1;
CREATE INDEX ix_assignments_officer ON application_assignments(assigned_to, is_active);

CREATE TABLE application_corrections (
  id                   INTEGER PRIMARY KEY,
  application_id       INTEGER NOT NULL REFERENCES applications(id) ON DELETE RESTRICT,
  requested_by         INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  returned_from        TEXT NOT NULL CHECK (returned_from IN
                         ('clerk_review','reviewer_review','final_review')),
  correction_reason    TEXT NOT NULL CHECK (length(trim(correction_reason)) > 0),
  resubmitted_at       TEXT,
  resubmitted_by       INTEGER REFERENCES users(id) ON DELETE RESTRICT,
  resubmission_remarks TEXT,
  created_at           TEXT NOT NULL,
  CHECK ((resubmitted_at IS NULL) = (resubmitted_by IS NULL)),
  CHECK (resubmitted_at IS NULL OR length(trim(coalesce(resubmission_remarks,''))) > 0)
);
CREATE INDEX ix_corrections_application ON application_corrections(application_id);
CREATE UNIQUE INDEX ux_corrections_one_open ON application_corrections(application_id) WHERE resubmitted_at IS NULL;

CREATE TABLE workflow_events (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  application_id INTEGER NOT NULL REFERENCES applications(id) ON DELETE RESTRICT,
  category       TEXT NOT NULL CHECK (category IN ('workflow','record','document','ai')),
  action         TEXT NOT NULL,
  actor_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  actor_name     TEXT NOT NULL,   -- snapshot at time of action
  actor_role     TEXT NOT NULL,   -- snapshot at time of action
  from_status    TEXT CHECK (from_status IN
                   ('submitted','clerk_review','reviewer_review','final_review',
                    'returned','resubmitted','approved','rejected')),
  to_status      TEXT NOT NULL CHECK (to_status IN
                   ('submitted','clerk_review','reviewer_review','final_review',
                    'returned','resubmitted','approved','rejected')),
  remarks        TEXT,
  correction_id  INTEGER REFERENCES application_corrections(id) ON DELETE RESTRICT,
  details_json   TEXT CHECK (details_json IS NULL OR json_valid(details_json)),
  created_at     TEXT NOT NULL
);
CREATE INDEX ix_events_application ON workflow_events(application_id, id);

CREATE TRIGGER trg_events_no_update BEFORE UPDATE ON workflow_events
BEGIN SELECT RAISE(ABORT, 'workflow_events is append-only'); END;
CREATE TRIGGER trg_events_no_delete BEFORE DELETE ON workflow_events
BEGIN SELECT RAISE(ABORT, 'workflow_events is append-only'); END;

CREATE TABLE ai_reviews (
  id                  INTEGER PRIMARY KEY,
  application_id      INTEGER NOT NULL REFERENCES applications(id) ON DELETE RESTRICT,
  officer_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  stage               TEXT NOT NULL CHECK (stage IN ('clerk_review','reviewer_review','final_review')),
  language            TEXT NOT NULL CHECK (language IN ('mr','en')),
  provider            TEXT NOT NULL CHECK (provider IN ('gemini','rules')),
  model               TEXT,
  fallback_reason     TEXT,
  application_version INTEGER NOT NULL,
  request_summary     TEXT NOT NULL,
  response_json       TEXT NOT NULL CHECK (json_valid(response_json)),
  created_at          TEXT NOT NULL
);
CREATE INDEX ix_ai_reviews_application ON ai_reviews(application_id, id);

CREATE TABLE ai_finding_feedback (
  id           INTEGER PRIMARY KEY,
  ai_review_id INTEGER NOT NULL REFERENCES ai_reviews(id) ON DELETE RESTRICT,
  finding_id   TEXT NOT NULL,
  officer_id   INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  decision     TEXT NOT NULL CHECK (decision IN ('accepted','ignored','overridden')),
  remarks      TEXT,
  created_at   TEXT NOT NULL,
  UNIQUE (ai_review_id, finding_id)
);

CREATE TABLE system_settings (
  id            INTEGER PRIMARY KEY,
  setting_key   TEXT NOT NULL UNIQUE,
  setting_value TEXT NOT NULL CHECK (json_valid(setting_value)),
  updated_by    INTEGER REFERENCES users(id) ON DELETE RESTRICT,
  updated_at    TEXT NOT NULL
);
