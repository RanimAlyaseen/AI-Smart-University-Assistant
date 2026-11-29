-- Schema smoke test for schema.sql V0.2 (17 checks; V0.1 checks 1-9 kept, 10-17 added for PA-02 to PA-05). Uses SYNTHETIC data only. Run on an empty database after schema.sql.
-- Each block prints PASS or raises. This proves database-level constraints only, not application behaviour.
\set ON_ERROR_STOP on
BEGIN;

INSERT INTO user_account (id, email, password_hash, role) VALUES
 ('00000000-0000-0000-0000-0000000000a1','admin@example.test','$argon2id$synthetic','admin'),
 ('00000000-0000-0000-0000-0000000000b1','s1@example.test','$argon2id$synthetic','student'),
 ('00000000-0000-0000-0000-0000000000b2','s2@example.test','$argon2id$synthetic','student');
INSERT INTO academic_period (id, academic_year, term, start_date, end_date) VALUES
 ('00000000-0000-0000-0000-0000000000e1','2026-2027','fall','2026-09-21','2027-01-15');

-- Grading scheme draft with SYNTHETIC/provisional content
INSERT INTO reference_version (id, kind, reference_key, version_label, is_synthetic, source_citation)
VALUES ('00000000-0000-0000-0000-0000000000f1','grading_scheme','ISU-GRADING','dev-1',true,'BA V1.1 Section 38.1 (provisional)');
INSERT INTO grading_policy VALUES ('00000000-0000-0000-0000-0000000000f1','latest_attempt','provisional','as_received','provisional','half_up',2,'provisional','BA 38.2');
INSERT INTO grade_definition (reference_version_id, letter_code, coefficient, coefficient_status, gpa_inclusion, gpa_inclusion_status,
                              completion_classification, completion_classification_status, earned_credit, earned_credit_status, source_ref)
VALUES ('00000000-0000-0000-0000-0000000000f1','AA',4.00,'provisional','included','provisional','passed','provisional','eligible','provisional','[18] Art. 29'),
       ('00000000-0000-0000-0000-0000000000f1','BI',NULL,'not_applicable','unresolved','unresolved','passed','provisional','unresolved','unresolved','[18] Art. 29');

DO $$ BEGIN
  BEGIN
    INSERT INTO grade_definition (reference_version_id, letter_code, coefficient, coefficient_status, gpa_inclusion, gpa_inclusion_status,
                                  completion_classification, completion_classification_status, earned_credit, earned_credit_status, source_ref)
    VALUES ('00000000-0000-0000-0000-0000000000f1','XX',NULL,'not_applicable','included','provisional','passed','provisional','eligible','provisional','x');
    RAISE EXCEPTION 'FAIL: included grade without coefficient accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS 1: coefficient required for included grades'; END;
END $$;

DO $$ BEGIN
  BEGIN
    INSERT INTO grade_definition (reference_version_id, letter_code, coefficient, coefficient_status, gpa_inclusion, gpa_inclusion_status,
                                  completion_classification, completion_classification_status, earned_credit, earned_credit_status, source_ref)
    VALUES ('00000000-0000-0000-0000-0000000000f1','BZ',NULL,'not_applicable','unresolved','verified','passed','provisional','unresolved','unresolved','x');
    RAISE EXCEPTION 'FAIL: unresolved value marked verified';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS 2: an unresolved grade fact cannot carry a verified status (PA-03)'; END;
END $$;

DO $$ DECLARE v0 int; v1 int; BEGIN
  SELECT row_version INTO v0 FROM reference_version WHERE id='00000000-0000-0000-0000-0000000000f1';
  UPDATE grade_definition SET source_ref='[18] Art. 29 (p. 12)' WHERE letter_code='AA';
  SELECT row_version INTO v1 FROM reference_version WHERE id='00000000-0000-0000-0000-0000000000f1';
  IF v1 > v0 THEN RAISE NOTICE 'PASS 3: draft content change bumps the version row_version (% -> %) (PA-02)', v0, v1;
  ELSE RAISE EXCEPTION 'FAIL: content change did not bump row_version'; END IF;
END $$;

UPDATE reference_version SET status='verified', verified_at=now(), verified_by_name='DEV SEED - NOT HUMAN VERIFIED' WHERE id='00000000-0000-0000-0000-0000000000f1';
UPDATE reference_version SET status='published', published_at=now() WHERE id='00000000-0000-0000-0000-0000000000f1';

DO $$ BEGIN
  BEGIN
    UPDATE grade_definition SET coefficient = 3.9 WHERE letter_code='AA';
    RAISE EXCEPTION 'FAIL: published content edited';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS 4: published reference content is immutable'; END;
END $$;

DO $$ BEGIN
  BEGIN
    INSERT INTO reference_version (kind, reference_key, version_label, status, verified_at, verified_by_name, source_citation, published_at)
    VALUES ('grading_scheme','ISU-GRADING','dev-2','published',now(),'x','x',now());
    RAISE EXCEPTION 'FAIL: two published versions for one key';
  EXCEPTION WHEN unique_violation THEN RAISE NOTICE 'PASS 5: one published version per reference key'; END;
END $$;

-- Student records and ownership-preserving composite FKs
INSERT INTO course_record (id, student_id, course_code, course_title, entry_source)
VALUES ('00000000-0000-0000-0000-0000000000c1','00000000-0000-0000-0000-0000000000b1','SWE307','Software Systems Analysis and Design','manual');
INSERT INTO course_attempt (student_id, course_record_id, academic_period_id, attempt_no, ects, grade_state, letter_grade)
VALUES ('00000000-0000-0000-0000-0000000000b1','00000000-0000-0000-0000-0000000000c1','00000000-0000-0000-0000-0000000000e1',1,6,'graded','AA');

DO $$ DECLARE v int; n int; BEGIN
  SELECT row_version INTO v FROM course_record WHERE id='00000000-0000-0000-0000-0000000000c1';
  IF v <> 2 THEN RAISE EXCEPTION 'FAIL: attempt insert did not bump course_record (row_version %)', v; END IF;
  -- atomic compare-and-update as the application performs it: stale expected version updates nothing
  UPDATE course_record SET course_title='Renamed' WHERE id='00000000-0000-0000-0000-0000000000c1'
     AND student_id='00000000-0000-0000-0000-0000000000b1' AND row_version = 1;
  GET DIAGNOSTICS n = ROW_COUNT;
  IF n <> 0 THEN RAISE EXCEPTION 'FAIL: stale If-Match updated a row'; END IF;
  UPDATE course_record SET course_title='Renamed' WHERE id='00000000-0000-0000-0000-0000000000c1'
     AND student_id='00000000-0000-0000-0000-0000000000b1' AND row_version = 2;
  GET DIAGNOSTICS n = ROW_COUNT;
  SELECT row_version INTO v FROM course_record WHERE id='00000000-0000-0000-0000-0000000000c1';
  IF n = 1 AND v = 3 THEN RAISE NOTICE 'PASS 6: child insert bumps parent; stale compare-and-update changes 0 rows; current one increments to 3 (PA-02)';
  ELSE RAISE EXCEPTION 'FAIL: compare-and-update n=% v=%', n, v; END IF;
END $$;

DO $$ BEGIN
  BEGIN
    UPDATE course_record SET row_version = 1 WHERE id='00000000-0000-0000-0000-0000000000c1';
    IF (SELECT row_version FROM course_record WHERE id='00000000-0000-0000-0000-0000000000c1') = 4 THEN
      RAISE NOTICE 'PASS 7: application cannot set row_version backwards; trigger always increments (PA-02)';
    ELSE RAISE EXCEPTION 'FAIL: row_version was set by the application'; END IF;
  END;
END $$;

DO $$ BEGIN
  BEGIN
    INSERT INTO timetable_slot (student_id, course_record_id, academic_period_id, day_of_week, start_time, end_time)
    VALUES ('00000000-0000-0000-0000-0000000000b2','00000000-0000-0000-0000-0000000000c1','00000000-0000-0000-0000-0000000000e1',1,'09:00','11:00');
    RAISE EXCEPTION 'FAIL: slot linked to another student''s course';
  EXCEPTION WHEN foreign_key_violation THEN RAISE NOTICE 'PASS 8: cross-student reference rejected (ASR-01)'; END;
END $$;

DO $$ BEGIN
  BEGIN
    INSERT INTO timetable_slot (student_id, course_record_id, academic_period_id, day_of_week, start_time, end_time)
    VALUES ('00000000-0000-0000-0000-0000000000b1','00000000-0000-0000-0000-0000000000c1','00000000-0000-0000-0000-0000000000e1',1,'11:00','09:00');
    RAISE EXCEPTION 'FAIL: invalid interval accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS 9: invalid interval rejected (FR-05)'; END;
END $$;

DO $$ BEGIN
  BEGIN
    INSERT INTO course_attempt (student_id, course_record_id, academic_period_id, attempt_no, ects, grade_state, letter_grade)
    VALUES ('00000000-0000-0000-0000-0000000000b1','00000000-0000-0000-0000-0000000000c1','00000000-0000-0000-0000-0000000000e1',2,0,'pending',NULL);
    RAISE EXCEPTION 'FAIL: zero ECTS accepted';
  EXCEPTION WHEN check_violation THEN RAISE NOTICE 'PASS 10: non-positive ECTS rejected (BR-03)'; END;
END $$;

INSERT INTO study_plan (id, student_id, academic_period_id, title, start_date, end_date, parameters)
VALUES ('00000000-0000-0000-0000-0000000000d1','00000000-0000-0000-0000-0000000000b1','00000000-0000-0000-0000-0000000000e1','Week 10','2026-11-30','2026-12-06','{}');
INSERT INTO study_session (student_id, study_plan_id, session_date, start_time, end_time, activity, origin)
VALUES ('00000000-0000-0000-0000-0000000000b1','00000000-0000-0000-0000-0000000000d1','2026-12-01','18:00','19:00','Revise UML','generated');
DO $$ BEGIN
  IF (SELECT row_version FROM study_plan WHERE id='00000000-0000-0000-0000-0000000000d1') = 2
  THEN RAISE NOTICE 'PASS 11: session insert bumps the plan ETag (PA-02)'; ELSE RAISE EXCEPTION 'FAIL: plan not bumped'; END IF;
END $$;
DO $$ BEGIN
  BEGIN
    INSERT INTO study_session (student_id, study_plan_id, session_date, start_time, end_time, activity, origin)
    VALUES ('00000000-0000-0000-0000-0000000000b1','00000000-0000-0000-0000-0000000000d1','2026-12-01','18:30','19:30','Overlap','manual');
    RAISE EXCEPTION 'FAIL: overlapping sessions accepted';
  EXCEPTION WHEN exclusion_violation THEN RAISE NOTICE 'PASS 12: overlapping sessions in one plan rejected (BR-11)'; END;
END $$;

UPDATE study_plan SET status='saved', saved_at=now() WHERE id='00000000-0000-0000-0000-0000000000d1';
INSERT INTO study_plan (id, student_id, academic_period_id, title, start_date, end_date, parameters)
VALUES ('00000000-0000-0000-0000-0000000000d2','00000000-0000-0000-0000-0000000000b1','00000000-0000-0000-0000-0000000000e1','Draft overlapping','2026-12-03','2026-12-10','{}');
DO $$ BEGIN RAISE NOTICE 'PASS 13: a draft may overlap a saved plan (drafts are work in progress)'; END $$;
DO $$ BEGIN
  BEGIN
    UPDATE study_plan SET status='saved', saved_at=now() WHERE id='00000000-0000-0000-0000-0000000000d2';
    RAISE EXCEPTION 'FAIL: overlapping saved plans accepted';
  EXCEPTION WHEN exclusion_violation THEN RAISE NOTICE 'PASS 14: two saved plans of one student cannot overlap in dates (PA-05)'; END;
END $$;
INSERT INTO study_plan (student_id, academic_period_id, title, start_date, end_date, parameters, status, saved_at)
VALUES ('00000000-0000-0000-0000-0000000000b2','00000000-0000-0000-0000-0000000000e1','Other student','2026-11-30','2026-12-06','{}','saved',now());

DO $$ BEGIN
  BEGIN
    INSERT INTO completion_record (student_id, requirement_code, requirement_type, status)
    VALUES ('00000000-0000-0000-0000-0000000000b1','INTERNSHIP-1','internship','in_progress');
    RAISE EXCEPTION 'FAIL: completion record without curriculum version accepted';
  EXCEPTION WHEN not_null_violation THEN RAISE NOTICE 'PASS 15: completion records are bound to a curriculum version; other students'' plans are independent (PA-04, PA-05)'; END;
END $$;

-- Regulation retrieval (synthetic placeholder text, not regulation content)
INSERT INTO reference_version (id, kind, reference_key, version_label, is_synthetic, source_citation)
VALUES ('00000000-0000-0000-0000-0000000000f2','regulation','SYN-REG','dev-1',true,'SYNTHETIC test corpus');
INSERT INTO regulation_document VALUES ('00000000-0000-0000-0000-0000000000f2','Synthetic test regulation','en',NULL,NULL,NULL,false);
INSERT INTO regulation_section (reference_version_id, section_key, article_no, heading, body, display_order)
VALUES ('00000000-0000-0000-0000-0000000000f2','ART-1','1','Repeated courses','SYNTHETIC PLACEHOLDER. When a course is repeated the latest grade is used.',1),
       ('00000000-0000-0000-0000-0000000000f2','ART-2','2','Attendance','SYNTHETIC PLACEHOLDER. Attendance rules text.',2);
DO $$ DECLARE k text; BEGIN
  SELECT section_key INTO k FROM regulation_section
   WHERE search_vector @@ websearch_to_tsquery('english','repeated course grade')
   ORDER BY ts_rank_cd(search_vector, websearch_to_tsquery('english','repeated course grade')) DESC LIMIT 1;
  IF k = 'ART-1' THEN RAISE NOTICE 'PASS 16: full-text retrieval returns the relevant section';
  ELSE RAISE EXCEPTION 'FAIL: retrieval returned %', k; END IF;
END $$;

-- Deleting a draft version cascades through draft-only triggers
DELETE FROM reference_version WHERE id='00000000-0000-0000-0000-0000000000f2';
DO $$ BEGIN RAISE NOTICE 'PASS 17: draft version with content can be deleted'; END $$;

ROLLBACK;
