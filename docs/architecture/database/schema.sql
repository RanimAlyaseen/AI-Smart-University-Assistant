-- =====================================================================
-- AI Smart University Assistant - Physical database design V0.2
-- Status: PROPOSED (V0.2, pending Principal Architect review). Not implemented.
-- V0.2: strong row_version on every editable resource (PA-02), per-fact verification
-- statuses (PA-03), completion records bound to a curriculum version (PA-04),
-- non-overlapping saved plans and per-student write lock (PA-05), session-bound CSRF (PA-08).
-- Target: PostgreSQL 16. Reference DDL: the Alembic baseline migration
-- (0001_baseline) must produce an equivalent schema from SQLAlchemy models.
-- Conventions: snake_case singular table names; uuid PKs; enumerations as
-- text + CHECK (cheaper to migrate than PG enum types); timestamps in UTC.
-- Owner module (M1-M12) is stated in each table comment.
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS btree_gist;   -- exclusion constraint on study_session

-- ---------------------------------------------------------------------
-- Shared trigger: keep updated_at current
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END $$;

-- Optimistic concurrency (PA-02): every UPDATE of a versioned row increments row_version, whatever the
-- application sends. The application performs the atomic compare-and-update
--   UPDATE t SET ... WHERE id = :id AND <owner filter> AND row_version = :expected RETURNING row_version;
-- 0 rows -> re-select by id+owner: absent -> 404, present -> 412. The ETag is the strong value "<row_version>".
CREATE OR REPLACE FUNCTION touch_versioned_row() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at  := now();
  NEW.row_version := OLD.row_version + 1;
  RETURN NEW;
END $$;

-- Child changes bump the parent's version (PA-02): a parent ETag covers its embedded children.
-- TG_ARGV[0] = parent table, TG_ARGV[1] = FK column in the child that points to the parent id.
CREATE OR REPLACE FUNCTION bump_parent_row_version() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE v_parent uuid;
BEGIN
  IF TG_OP = 'DELETE' THEN v_parent := (to_jsonb(OLD) ->> TG_ARGV[1])::uuid;
  ELSE v_parent := (to_jsonb(NEW) ->> TG_ARGV[1])::uuid; END IF;
  EXECUTE format('UPDATE %I SET row_version = row_version WHERE id = $1', TG_ARGV[0]) USING v_parent;  -- touch trigger increments
  IF TG_OP = 'UPDATE' AND (to_jsonb(OLD) ->> TG_ARGV[1]) IS DISTINCT FROM (to_jsonb(NEW) ->> TG_ARGV[1]) THEN
    EXECUTE format('UPDATE %I SET row_version = row_version WHERE id = $1', TG_ARGV[0]) USING (to_jsonb(OLD) ->> TG_ARGV[1])::uuid;
  END IF;
  RETURN NULL;
END $$;

-- =====================================================================
-- M1 Identity and Access
-- =====================================================================
CREATE TABLE user_account (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email              text        NOT NULL CHECK (email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' AND length(email) <= 254),
  password_hash      text        NOT NULL,                  -- Argon2id encoded hash; never plaintext (BDE-01)
  role               text        NOT NULL CHECK (role IN ('student','admin')),
  status             text        NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled')),
  is_synthetic       boolean     NOT NULL DEFAULT true,     -- PR-13: demo accounts are synthetic
  failed_login_count smallint    NOT NULL DEFAULT 0 CHECK (failed_login_count >= 0),
  locked_until       timestamptz NULL,
  last_login_at      timestamptz NULL,
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX ux_user_account_email ON user_account (lower(email));
CREATE TRIGGER trg_user_account_updated BEFORE UPDATE ON user_account FOR EACH ROW EXECUTE FUNCTION set_updated_at();
COMMENT ON TABLE user_account IS 'M1. BDE-01 User Account. FPA D1.';

CREATE TABLE auth_session (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  token_hash    bytea       NOT NULL UNIQUE,          -- SHA-256 of the 256-bit random cookie token; raw token never stored
  csrf_token_hash bytea     NOT NULL,                 -- SHA-256 of the session-bound CSRF token (PA-08); token rotates with the session
  user_id       uuid        NOT NULL REFERENCES user_account(id) ON DELETE CASCADE,
  created_at    timestamptz NOT NULL DEFAULT now(),
  last_seen_at  timestamptz NOT NULL DEFAULT now(),
  idle_expires_at     timestamptz NOT NULL,         -- sliding, 30 min
  absolute_expires_at timestamptz NOT NULL,         -- fixed, 8 h
  revoked_at    timestamptz NULL,                     -- set on logout / disable (FR-01, TC-21)
  CHECK (absolute_expires_at > created_at)
);
CREATE INDEX ix_auth_session_user ON auth_session (user_id) WHERE revoked_at IS NULL;
COMMENT ON TABLE auth_session IS 'M1. Server-side revocable session (ADR-005). Internal control data, not an ILF.';

-- =====================================================================
-- M5 Academic Reference (shared, versioned reference data)
-- =====================================================================
CREATE TABLE academic_period (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  academic_year text     NOT NULL CHECK (academic_year ~ '^[0-9]{4}-[0-9]{4}$'),
  term          text     NOT NULL CHECK (term IN ('fall','spring','summer')),
  start_year    smallint GENERATED ALWAYS AS (substr(academic_year,1,4)::smallint) STORED,
  term_order    smallint GENERATED ALWAYS AS (CASE term WHEN 'fall' THEN 1 WHEN 'spring' THEN 2 ELSE 3 END) STORED,
  start_date    date NULL,
  end_date      date NULL,
  dates_are_synthetic boolean NOT NULL DEFAULT true,  -- true until dates are copied from the official calendar [10]
  created_at    timestamptz NOT NULL DEFAULT now(),
  updated_at    timestamptz NOT NULL DEFAULT now(),
  row_version   integer     NOT NULL DEFAULT 1 CHECK (row_version >= 1),
  UNIQUE (academic_year, term),
  CHECK (substr(academic_year,6,4)::int = substr(academic_year,1,4)::int + 1),
  CHECK (start_date IS NULL OR end_date IS NULL OR start_date < end_date)
);
CREATE TRIGGER trg_academic_period_updated BEFORE UPDATE ON academic_period FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE academic_period IS 'M5 (admin-maintained calendar, not versioned). BDE-05. FPA D2. Dates are required only for study planning (ADR-012).';

CREATE TABLE reference_version (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  kind             text NOT NULL CHECK (kind IN ('grading_scheme','curriculum','regulation')),
  reference_key    text NOT NULL CHECK (reference_key ~ '^[A-Za-z0-9._-]{2,64}$'),  -- e.g. ISU-GRADING, SE-0911001, ISU-UG-REG-EN
  version_label    text NOT NULL CHECK (length(version_label) BETWEEN 1 AND 64),
  status           text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','verified','published','archived')),
  is_synthetic     boolean NOT NULL DEFAULT false,      -- true for demo data that is NOT an official record
  effective_from   date NULL,
  effective_to     date NULL,
  source_url       text NULL,
  source_citation  text NULL,                            -- e.g. "[18] Art. 29-30, retrieved 2026-11-28"
  verified_by_name text NULL,                            -- human verifier (BDE-10 'verified by')
  verification_evidence text NULL,                       -- evidence reference, e.g. FF-06 file name
  verified_by      uuid NULL REFERENCES user_account(id),
  verified_at      timestamptz NULL,
  published_by     uuid NULL REFERENCES user_account(id),
  published_at     timestamptz NULL,
  archived_at      timestamptz NULL,
  supersedes_id    uuid NULL REFERENCES reference_version(id),
  created_by       uuid NULL REFERENCES user_account(id),
  created_at       timestamptz NOT NULL DEFAULT now(),
  updated_at       timestamptz NOT NULL DEFAULT now(),
  row_version      integer NOT NULL DEFAULT 1 CHECK (row_version >= 1),  -- strong ETag "<n>"; bumped by content changes too
  UNIQUE (kind, reference_key, version_label),
  CHECK (effective_to IS NULL OR effective_from IS NULL OR effective_from <= effective_to),
  CHECK (status = 'draft' OR (verified_at IS NOT NULL AND verified_by_name IS NOT NULL AND source_citation IS NOT NULL)),
  CHECK (status <> 'published' OR published_at IS NOT NULL),
  CHECK (status <> 'archived' OR archived_at IS NOT NULL)
);
-- At most one published version per reference key (applicable version, BR-13)
CREATE UNIQUE INDEX ux_reference_version_one_published ON reference_version (kind, reference_key) WHERE status = 'published';
CREATE INDEX ix_reference_version_kind_status ON reference_version (kind, status);
CREATE TRIGGER trg_reference_version_updated BEFORE UPDATE ON reference_version FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE reference_version IS 'M5. Lifecycle header for every reference set (ADR-009): draft -> verified -> published -> archived. BDE-07/08/10 version attributes.';

-- Content rows may only change while their version is a draft (immutability of verified/published data).
CREATE OR REPLACE FUNCTION forbid_non_draft_content_change() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE v_status text; v_id uuid;
BEGIN
  v_id := COALESCE(NEW.reference_version_id, OLD.reference_version_id);
  SELECT status INTO v_status FROM reference_version WHERE id = v_id;
  -- v_status IS NULL: parent version already deleted (cascade delete of a draft) -> allow
  IF v_status IS NOT NULL AND v_status <> 'draft' THEN
    RAISE EXCEPTION 'REFERENCE_VERSION_NOT_EDITABLE: version % is %', v_id, v_status USING ERRCODE = 'check_violation';
  END IF;
  RETURN COALESCE(NEW, OLD);
END $$;

CREATE TABLE grading_policy (
  reference_version_id     uuid PRIMARY KEY REFERENCES reference_version(id) ON DELETE CASCADE,
  repeat_policy            text NOT NULL DEFAULT 'latest_attempt' CHECK (repeat_policy IN ('latest_attempt')),
  repeat_policy_status     text NOT NULL CHECK (repeat_policy_status IN ('verified','provisional','unresolved')),
  semester_repeat_policy   text NOT NULL DEFAULT 'as_received' CHECK (semester_repeat_policy IN ('as_received')),
  semester_repeat_policy_status text NOT NULL CHECK (semester_repeat_policy_status IN ('verified','provisional','unresolved')),
  rounding_mode            text NOT NULL DEFAULT 'half_up' CHECK (rounding_mode IN ('half_up','half_even','truncate')),
  rounding_decimals        smallint NOT NULL DEFAULT 2 CHECK (rounding_decimals BETWEEN 0 AND 4),
  rounding_status          text NOT NULL CHECK (rounding_status IN ('verified','provisional','unresolved')),
  source_ref               text NOT NULL
);
COMMENT ON TABLE grading_policy IS 'M5. GPA policies (AR-03, AR-09, AR-10). Statuses drive GPA completeness (ADR-011). FPA D4A.';

CREATE TABLE grade_definition (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_version_id  uuid NOT NULL REFERENCES reference_version(id) ON DELETE CASCADE,
  letter_code           text NOT NULL CHECK (letter_code ~ '^[A-ZÇĞİÖŞÜ]{1,4}$'),
  description           text NULL,
  -- Four independent facts, each with its own verification status (PA-03).
  coefficient           numeric(3,2) NULL CHECK (coefficient BETWEEN 0 AND 4),
  coefficient_status    text NOT NULL CHECK (coefficient_status IN ('verified','provisional','unresolved','not_applicable')),
  gpa_inclusion         text NOT NULL CHECK (gpa_inclusion IN ('included','excluded','unresolved')),
  gpa_inclusion_status  text NOT NULL CHECK (gpa_inclusion_status IN ('verified','provisional','unresolved')),
  completion_classification text NOT NULL CHECK (completion_classification IN ('passed','conditional_pass','failed','in_progress','withdrawn','exempt','unresolved')),
  completion_classification_status text NOT NULL CHECK (completion_classification_status IN ('verified','provisional','unresolved')),
  earned_credit         text NOT NULL CHECK (earned_credit IN ('eligible','not_eligible','unresolved')),
  earned_credit_status  text NOT NULL CHECK (earned_credit_status IN ('verified','provisional','unresolved')),
  source_ref            text NOT NULL,
  UNIQUE (reference_version_id, letter_code),
  CHECK (gpa_inclusion <> 'included' OR coefficient IS NOT NULL),           -- never invent coefficients
  CHECK ((coefficient IS NULL) = (coefficient_status = 'not_applicable')),   -- a status only where a value exists
  -- an unresolved value can never carry a 'verified' status
  CHECK (gpa_inclusion <> 'unresolved' OR gpa_inclusion_status = 'unresolved'),
  CHECK (completion_classification <> 'unresolved' OR completion_classification_status = 'unresolved'),
  CHECK (earned_credit <> 'unresolved' OR earned_credit_status = 'unresolved')
);
CREATE TRIGGER trg_grade_definition_draft BEFORE INSERT OR UPDATE OR DELETE ON grade_definition FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
CREATE TRIGGER trg_grading_policy_draft BEFORE INSERT OR UPDATE OR DELETE ON grading_policy FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE grade_definition IS 'M5. BDE-07 Grading Rule: coefficient, GPA inclusion, completion classification and earned-credit eligibility are separate facts, each with its own verification status (C-03, PA-03). FPA D4A.';

CREATE TABLE curriculum (
  reference_version_id uuid PRIMARY KEY REFERENCES reference_version(id) ON DELETE CASCADE,
  program_code         text NOT NULL CHECK (program_code ~ '^[A-Za-z0-9-]{3,20}$'),
  program_name         text NOT NULL,
  language             text NOT NULL CHECK (language IN ('en','tr')),
  cohort_label         text NOT NULL,                   -- e.g. "2023 entry"; must come from the official source
  required_total_ects  numeric(5,1) NOT NULL CHECK (required_total_ects > 0),
  min_graduation_gpa   numeric(3,2) NOT NULL CHECK (min_graduation_gpa BETWEEN 0 AND 4),
  total_ects_status    text NOT NULL CHECK (total_ects_status IN ('verified','provisional','unresolved')),
  min_gpa_status       text NOT NULL CHECK (min_gpa_status IN ('verified','provisional','unresolved'))
);
CREATE TRIGGER trg_curriculum_draft BEFORE INSERT OR UPDATE OR DELETE ON curriculum FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE curriculum IS 'M5. BDE-08 Curriculum (one row per curriculum version). FPA D4B.';

CREATE TABLE curriculum_course (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_version_id uuid NOT NULL REFERENCES reference_version(id) ON DELETE CASCADE,
  course_code          text NOT NULL CHECK (course_code ~ '^[A-Z]{2,5}[0-9]{3,4}[A-Z]?$'),
  title                text NOT NULL,
  ects                 numeric(4,1) NOT NULL CHECK (ects > 0 AND ects <= 60),
  recommended_semester smallint NULL CHECK (recommended_semester BETWEEN 1 AND 12),
  course_type          text NOT NULL CHECK (course_type IN ('compulsory','elective','other')),
  UNIQUE (reference_version_id, course_code)
);
CREATE TRIGGER trg_curriculum_course_draft BEFORE INSERT OR UPDATE OR DELETE ON curriculum_course FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE curriculum_course IS 'M5. Course catalogue of a curriculum version (student course picker; RA-11). FPA D4B.';

CREATE TABLE elective_group (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_version_id  uuid NOT NULL REFERENCES reference_version(id) ON DELETE CASCADE,
  group_code            text NOT NULL CHECK (group_code ~ '^[A-Za-z0-9_-]{1,32}$'),
  name                  text NOT NULL,
  required_ects         numeric(5,1) NULL CHECK (required_ects > 0),
  required_course_count smallint NULL CHECK (required_course_count > 0),
  UNIQUE (reference_version_id, group_code),
  UNIQUE (id, reference_version_id),
  CHECK (required_ects IS NOT NULL OR required_course_count IS NOT NULL)
);
CREATE TRIGGER trg_elective_group_draft BEFORE INSERT OR UPDATE OR DELETE ON elective_group FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();

CREATE TABLE elective_group_course (
  reference_version_id uuid NOT NULL,
  elective_group_id    uuid NOT NULL,
  course_code          text NOT NULL,
  PRIMARY KEY (elective_group_id, course_code),
  FOREIGN KEY (elective_group_id, reference_version_id) REFERENCES elective_group(id, reference_version_id) ON DELETE CASCADE,
  FOREIGN KEY (reference_version_id, course_code) REFERENCES curriculum_course(reference_version_id, course_code) ON DELETE CASCADE
);
CREATE TRIGGER trg_elective_group_course_draft BEFORE INSERT OR UPDATE OR DELETE ON elective_group_course FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE elective_group_course IS 'M5. Membership of courses in elective groups (RA-11, AR-12). FPA D4B.';

CREATE TABLE curriculum_requirement (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_version_id uuid NOT NULL REFERENCES reference_version(id) ON DELETE CASCADE,
  requirement_code     text NOT NULL CHECK (requirement_code ~ '^[A-Za-z0-9_-]{1,32}$'),
  requirement_type     text NOT NULL CHECK (requirement_type IN ('compulsory_course','elective_group','internship','capstone','practical','other')),
  course_code          text NULL,
  elective_group_id    uuid NULL,
  description          text NOT NULL,
  evaluation_order     smallint NOT NULL DEFAULT 100,
  interpretation_status text NOT NULL CHECK (interpretation_status IN ('verified','provisional','unresolved')),
  source_ref           text NOT NULL,
  UNIQUE (reference_version_id, requirement_code),
  FOREIGN KEY (reference_version_id, course_code) REFERENCES curriculum_course(reference_version_id, course_code),
  FOREIGN KEY (elective_group_id, reference_version_id) REFERENCES elective_group(id, reference_version_id),
  CHECK (requirement_type <> 'compulsory_course' OR course_code IS NOT NULL),
  CHECK (requirement_type <> 'elective_group'   OR elective_group_id IS NOT NULL),
  CHECK (requirement_type IN ('compulsory_course','elective_group') OR (course_code IS NULL AND elective_group_id IS NULL))
);
CREATE TRIGGER trg_curriculum_requirement_draft BEFORE INSERT OR UPDATE OR DELETE ON curriculum_requirement FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE curriculum_requirement IS 'M5. BDE-09. Total ECTS and minimum GPA live on curriculum, not here. FPA D4B.';

CREATE TABLE course_equivalency (
  id                    uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_version_id  uuid NOT NULL REFERENCES reference_version(id) ON DELETE CASCADE,
  from_course_code      text NOT NULL CHECK (from_course_code ~ '^[A-Z]{2,5}[0-9]{3,4}[A-Z]?$'),
  to_course_code        text NOT NULL,
  interpretation_status text NOT NULL CHECK (interpretation_status IN ('verified','provisional','unresolved')),
  source_ref            text NOT NULL,
  UNIQUE (reference_version_id, from_course_code, to_course_code),
  FOREIGN KEY (reference_version_id, to_course_code) REFERENCES curriculum_course(reference_version_id, course_code)
);
CREATE TRIGGER trg_course_equivalency_draft BEFORE INSERT OR UPDATE OR DELETE ON course_equivalency FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE course_equivalency IS 'M5. Approved equivalencies (AR-15). Non-verified rows make the affected requirement unresolved. FPA D4B.';

CREATE TABLE regulation_document (
  reference_version_id uuid PRIMARY KEY REFERENCES reference_version(id) ON DELETE CASCADE,
  title           text NOT NULL,
  language        text NOT NULL CHECK (language IN ('en','tr')),
  document_url    text NULL,
  effective_date  date NULL,
  retrieved_at    timestamptz NULL,
  is_controlling_text boolean NOT NULL DEFAULT false     -- Turkish text prevails (BD-13); English is a translation
);
CREATE TRIGGER trg_regulation_document_draft BEFORE INSERT OR UPDATE OR DELETE ON regulation_document FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE regulation_document IS 'M5. BDE-10 Regulation Document (version metadata lives in reference_version). FPA D4C.';

CREATE TABLE regulation_section (
  id                   uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  reference_version_id uuid NOT NULL REFERENCES regulation_document(reference_version_id) ON DELETE CASCADE,
  section_key          text NOT NULL CHECK (section_key ~ '^[A-Za-z0-9._-]{1,32}$'),   -- e.g. ART-29, ART-29-3
  article_no           text NULL,
  heading              text NULL,
  page_ref             text NULL,
  body                 text NOT NULL CHECK (length(body) BETWEEN 1 AND 20000),
  display_order        integer NOT NULL,
  search_config        regconfig NOT NULL DEFAULT 'english',
  search_vector        tsvector GENERATED ALWAYS AS (
                          setweight(to_tsvector(search_config, coalesce(heading,'')), 'A') ||
                          setweight(to_tsvector(search_config, body), 'B')) STORED,
  UNIQUE (reference_version_id, section_key)
);
CREATE INDEX ix_regulation_section_fts ON regulation_section USING gin (search_vector);
CREATE TRIGGER trg_regulation_section_draft BEFORE INSERT OR UPDATE OR DELETE ON regulation_section FOR EACH ROW EXECUTE FUNCTION forbid_non_draft_content_change();
COMMENT ON TABLE regulation_section IS 'M5 (owner), read by M7 for retrieval. BDE-11. Article-level citation unit. FPA D4C.';

-- =====================================================================
-- M2 Student Profile
-- =====================================================================
CREATE TABLE student_profile (
  student_id              uuid PRIMARY KEY REFERENCES user_account(id) ON DELETE CASCADE,
  display_name            text NULL CHECK (length(display_name) <= 80),     -- pseudonym; no legal name (BDE-02, PR-01)
  curriculum_version_id   uuid NULL REFERENCES reference_version(id),       -- pinned curriculum version (BR-05)
  weekly_study_hours_target smallint NULL CHECK (weekly_study_hours_target BETWEEN 0 AND 80),
  created_at              timestamptz NOT NULL DEFAULT now(),
  updated_at              timestamptz NOT NULL DEFAULT now(),
  row_version             integer     NOT NULL DEFAULT 1 CHECK (row_version >= 1)
);
CREATE TRIGGER trg_student_profile_updated BEFORE UPDATE ON student_profile FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE student_profile IS 'M2. BDE-02. Program code and cohort are read from the pinned curriculum version, not duplicated. FPA D1.';

-- =====================================================================
-- M3 Academic Records (student-owned)
-- =====================================================================
CREATE TABLE course_record (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id   uuid NOT NULL REFERENCES user_account(id) ON DELETE CASCADE,
  course_code  text NOT NULL CHECK (course_code ~ '^[A-Z]{2,5}[0-9]{3,4}[A-Z]?$'),
  course_title text NOT NULL CHECK (length(course_title) BETWEEN 1 AND 160),
  entry_source text NOT NULL CHECK (entry_source IN ('catalogue','manual')),     -- picked from curriculum catalogue or typed
  data_origin  text NOT NULL DEFAULT 'student_entered' CHECK (data_origin IN ('student_entered','verified')),
  created_at   timestamptz NOT NULL DEFAULT now(),
  updated_at   timestamptz NOT NULL DEFAULT now(),
  row_version  integer     NOT NULL DEFAULT 1 CHECK (row_version >= 1),   -- covers embedded attempts (bumped by course_attempt changes)
  UNIQUE (student_id, course_code),
  UNIQUE (id, student_id)                                  -- target of ownership-preserving composite FKs
);
CREATE TRIGGER trg_course_record_updated BEFORE UPDATE ON course_record FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE course_record IS 'M3. BDE-03: one row per course per student; periods and credits belong to attempts (RA-26). FPA D2.';

CREATE TABLE course_attempt (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id         uuid NOT NULL,
  course_record_id   uuid NOT NULL,
  academic_period_id uuid NOT NULL REFERENCES academic_period(id),
  attempt_no         smallint NOT NULL CHECK (attempt_no BETWEEN 1 AND 10),
  ects               numeric(4,1) NOT NULL CHECK (ects > 0 AND ects <= 30),       -- BR-03
  grade_state        text NOT NULL CHECK (grade_state IN ('pending','graded')),   -- pending = no grade yet (BR-06)
  letter_grade       text NULL CHECK (letter_grade ~ '^[A-ZÇĞİÖŞÜ]{1,4}$'),
  data_origin        text NOT NULL DEFAULT 'student_entered' CHECK (data_origin IN ('student_entered','verified')),
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now(),
  row_version        integer     NOT NULL DEFAULT 1 CHECK (row_version >= 1),
  FOREIGN KEY (course_record_id, student_id) REFERENCES course_record(id, student_id) ON DELETE CASCADE,
  UNIQUE (course_record_id, attempt_no),
  UNIQUE (course_record_id, academic_period_id),
  UNIQUE (id, student_id),
  CHECK ((grade_state = 'graded') = (letter_grade IS NOT NULL))
);
CREATE INDEX ix_course_attempt_student_period ON course_attempt (student_id, academic_period_id);
CREATE TRIGGER trg_course_attempt_updated BEFORE UPDATE ON course_attempt FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE course_attempt IS 'M3. BDE-04. All attempts preserved (BR-07); grade points are derived on read, never stored (ADR-010). FPA D2.';

CREATE TABLE completion_record (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id         uuid NOT NULL REFERENCES user_account(id) ON DELETE CASCADE,
  curriculum_version_id uuid NOT NULL REFERENCES reference_version(id),          -- curriculum version the record was declared against (PA-04)
  requirement_code   text NOT NULL CHECK (requirement_code ~ '^[A-Za-z0-9_-]{1,32}$'),  -- must exist in that version (checked by M3 via M5)
  requirement_type   text NOT NULL CHECK (requirement_type IN ('internship','capstone','practical','other')),
  status             text NOT NULL CHECK (status IN ('incomplete','in_progress','completed','unresolved')),
  completed_on       date NULL,
  evidence_origin    text NOT NULL DEFAULT 'student_entered' CHECK (evidence_origin IN ('student_entered','verified')),
  note               text NULL CHECK (length(note) <= 500),
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now(),
  row_version        integer     NOT NULL DEFAULT 1 CHECK (row_version >= 1),
  UNIQUE (student_id, curriculum_version_id, requirement_code),
  CHECK (status <> 'completed' OR completed_on IS NOT NULL)
);
CREATE TRIGGER trg_completion_record_updated BEFORE UPDATE ON completion_record FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE completion_record IS 'M3. BDE-14 for non-course obligations (internship, capstone, practical). Course completion is derived from attempts; a non-course requirement is never satisfied by an attempt (no double counting). Records declared against another curriculum version than the pinned one are reported, never silently reused (PA-04). FPA D2.';

-- =====================================================================
-- M4 Timetable (student-owned, weekly recurring within a period)
-- =====================================================================
CREATE TABLE timetable_slot (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id         uuid NOT NULL,
  course_record_id   uuid NOT NULL,
  academic_period_id uuid NOT NULL REFERENCES academic_period(id),
  day_of_week        smallint NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),   -- ISO 8601: 1 = Monday
  start_time         time NOT NULL,
  end_time           time NOT NULL,
  location           text NULL CHECK (length(location) <= 80),
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now(),
  row_version        integer     NOT NULL DEFAULT 1 CHECK (row_version >= 1),
  FOREIGN KEY (course_record_id, student_id) REFERENCES course_record(id, student_id) ON DELETE CASCADE,
  CHECK (start_time < end_time),                                               -- invalid intervals rejected (FR-05)
  UNIQUE (student_id, course_record_id, academic_period_id, day_of_week, start_time)
);
CREATE INDEX ix_timetable_slot_lookup ON timetable_slot (student_id, academic_period_id, day_of_week);
CREATE TRIGGER trg_timetable_slot_updated BEFORE UPDATE ON timetable_slot FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE timetable_slot IS 'M4. BDE-06. Overlaps are allowed but flagged on read (13.2), so no exclusion constraint. FPA D3.';

-- =====================================================================
-- M10 Study Planner (student-owned, dated sessions)
-- =====================================================================
CREATE TABLE study_plan (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id         uuid NOT NULL REFERENCES user_account(id) ON DELETE CASCADE,
  academic_period_id uuid NOT NULL REFERENCES academic_period(id),
  title              text NOT NULL CHECK (length(title) BETWEEN 1 AND 120),
  start_date         date NOT NULL,
  end_date           date NOT NULL,
  status             text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','saved')),
  parameters         jsonb NOT NULL,         -- PlanParameters schema (availability windows, priorities, limits); validated by API
  generated_at       timestamptz NULL,
  saved_at           timestamptz NULL,
  created_at         timestamptz NOT NULL DEFAULT now(),
  updated_at         timestamptz NOT NULL DEFAULT now(),
  row_version        integer NOT NULL DEFAULT 1 CHECK (row_version >= 1),  -- covers embedded sessions (bumped by study_session changes)
  UNIQUE (id, student_id),
  CHECK (start_date <= end_date AND end_date - start_date <= 55),             -- max 8 weeks
  CHECK (status <> 'saved' OR saved_at IS NOT NULL),
  -- Saved plans of one student never overlap in dates (PA-05). With the per-plan session exclusion below this
  -- guarantees that no two saved sessions of a student overlap, even under concurrent saves.
  EXCLUDE USING gist (student_id WITH =, daterange(start_date, end_date, '[]') WITH &&) WHERE (status = 'saved')
);
CREATE INDEX ix_study_plan_student ON study_plan (student_id, status);
CREATE TRIGGER trg_study_plan_updated BEFORE UPDATE ON study_plan FOR EACH ROW EXECUTE FUNCTION touch_versioned_row();
COMMENT ON TABLE study_plan IS 'M10. BDE-12. Draft <-> Saved. Saved plans of a student are date-disjoint (exclusion). Writes are serialised per student with pg_advisory_xact_lock (PA-05, applied by the service, see blueprint 6.4). FPA D5.';

CREATE TABLE study_session (
  id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id       uuid NOT NULL,
  study_plan_id    uuid NOT NULL,
  course_record_id uuid NULL,
  session_date     date NOT NULL,
  start_time       time NOT NULL,
  end_time         time NOT NULL,
  activity         text NOT NULL CHECK (length(activity) BETWEEN 1 AND 200),
  origin           text NOT NULL CHECK (origin IN ('generated','manual')),
  FOREIGN KEY (study_plan_id, student_id) REFERENCES study_plan(id, student_id) ON DELETE CASCADE,
  FOREIGN KEY (course_record_id, student_id) REFERENCES course_record(id, student_id) ON DELETE CASCADE,
  CHECK (start_time < end_time),
  EXCLUDE USING gist (study_plan_id WITH =,
                      tsrange(session_date + start_time, session_date + end_time) WITH &&)   -- no overlaps within a plan
);
CREATE INDEX ix_study_session_student_date ON study_session (student_id, session_date);
COMMENT ON TABLE study_session IS 'M10. BDE-13. No overlap inside a plan (exclusion); no overlap across saved plans (date-disjoint plans). Overlap with weekly classes is revalidated on every read because the timetable may change after saving (PA-05). FPA D5.';

-- =====================================================================
-- M12 Security Events
-- =====================================================================
CREATE TABLE security_event (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  occurred_at   timestamptz NOT NULL DEFAULT now(),
  event_type    text NOT NULL CHECK (event_type IN ('login_success','login_failure','logout','session_expired',
                                                    'account_locked','access_denied','reference_version_changed')),
  actor_user_id uuid NULL REFERENCES user_account(id) ON DELETE SET NULL,
  target_type   text NULL CHECK (target_type IN ('user_account','reference_version','resource')),
  target_id     uuid NULL,
  outcome       text NOT NULL CHECK (outcome IN ('success','rejected')),
  detail_code   text NULL CHECK (length(detail_code) <= 64)   -- machine code only; no passwords, tokens, AI text (PR-12)
);
CREATE INDEX ix_security_event_time ON security_event (occurred_at);
COMMENT ON TABLE security_event IS 'M12. BDE-15. Retention 30 days (40.2, provisional) via purge command. Internal control data.';

-- =====================================================================
-- Parent version bumps (PA-02): a change to a child row changes the parent's strong ETag
-- =====================================================================
CREATE TRIGGER trg_course_attempt_bump_record AFTER INSERT OR UPDATE OR DELETE ON course_attempt
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('course_record', 'course_record_id');
CREATE TRIGGER trg_study_session_bump_plan AFTER INSERT OR UPDATE OR DELETE ON study_session
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('study_plan', 'study_plan_id');
CREATE TRIGGER trg_grading_policy_bump_version AFTER INSERT OR UPDATE OR DELETE ON grading_policy
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_grade_definition_bump_version AFTER INSERT OR UPDATE OR DELETE ON grade_definition
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_curriculum_bump_version AFTER INSERT OR UPDATE OR DELETE ON curriculum
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_curriculum_course_bump_version AFTER INSERT OR UPDATE OR DELETE ON curriculum_course
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_elective_group_bump_version AFTER INSERT OR UPDATE OR DELETE ON elective_group
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_elective_group_course_bump_version AFTER INSERT OR UPDATE OR DELETE ON elective_group_course
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_curriculum_requirement_bump_version AFTER INSERT OR UPDATE OR DELETE ON curriculum_requirement
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_course_equivalency_bump_version AFTER INSERT OR UPDATE OR DELETE ON course_equivalency
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_regulation_document_bump_version AFTER INSERT OR UPDATE OR DELETE ON regulation_document
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
CREATE TRIGGER trg_regulation_section_bump_version AFTER INSERT OR UPDATE OR DELETE ON regulation_section
  FOR EACH ROW EXECUTE FUNCTION bump_parent_row_version('reference_version', 'reference_version_id');
