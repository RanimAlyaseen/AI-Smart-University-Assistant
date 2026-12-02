from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.http_contract import ProblemDetailError
from app.core.student_lock import acquire_student_lock
from app.modules.records.models import CourseAttempt, CourseRecord
from app.modules.records.schemas import AttemptCreateIn, AttemptUpdateIn, CourseRecordCreateIn


def _bump_record_version(db: Session, record: CourseRecord) -> None:
    record.row_version += 1
    db.flush()


def list_student_course_records(
    db: Session, student_id: str, academic_period_id: str | None = None
) -> list[dict[str, object]]:
    stmt = (
        select(CourseRecord)
        .where(CourseRecord.student_id == student_id)
        .order_by(CourseRecord.course_code)
    )
    records = list(db.scalars(stmt).all())
    result: list[dict[str, object]] = []
    for rec in records:
        attempts_stmt = (
            select(CourseAttempt)
            .where(CourseAttempt.course_record_id == rec.id, CourseAttempt.student_id == student_id)
            .order_by(CourseAttempt.attempt_no)
        )
        attempts = list(db.scalars(attempts_stmt).all())
        if academic_period_id is not None:
            attempts = [a for a in attempts if a.academic_period_id == academic_period_id]
            if not attempts:
                continue
        result.append(
            {
                "id": rec.id,
                "student_id": rec.student_id,
                "course_code": rec.course_code,
                "course_title": rec.course_title,
                "entry_source": rec.entry_source,
                "data_origin": rec.data_origin,
                "row_version": rec.row_version,
                "attempts": attempts,
            }
        )
    return result


def get_owned_course_record(db: Session, student_id: str, record_id: str) -> CourseRecord:
    record = db.get(CourseRecord, record_id)
    if record is None:
        raise ProblemDetailError(
            status=404,
            title="Not Found",
            detail=f"Course record '{record_id}' was not found.",
            code="COURSE_RECORD_NOT_FOUND",
        )
    if record.student_id != student_id:
        raise ProblemDetailError(
            status=403,
            title="Forbidden",
            detail="You do not have access to another student's course record.",
            code="OWNERSHIP_VIOLATION",
        )
    return record


def create_course_record(
    db: Session, student_id: str, payload: CourseRecordCreateIn
) -> dict[str, object]:
    with acquire_student_lock(db, student_id):
        existing = db.scalar(
            select(CourseRecord).where(
                CourseRecord.student_id == student_id,
                CourseRecord.course_code == payload.course_code,
            )
        )
        if existing is not None:
            raise ProblemDetailError(
                status=409,
                title="Conflict",
                detail=(
                    f"Course record for '{payload.course_code}' already exists for this student."
                ),
                code="DUPLICATE_COURSE_RECORD",
            )

        record = CourseRecord(
            student_id=student_id,
            course_code=payload.course_code,
            course_title=payload.course_title,
            entry_source=payload.entry_source,
            data_origin="student_entered",
        )
        db.add(record)
        db.flush()

        attempts: list[CourseAttempt] = []
        if payload.first_attempt is not None:
            attempt = CourseAttempt(
                student_id=student_id,
                course_record_id=record.id,
                academic_period_id=payload.first_attempt.academic_period_id,
                attempt_no=payload.first_attempt.attempt_no,
                ects=payload.first_attempt.ects,
                grade_state=payload.first_attempt.grade_state,
                letter_grade=payload.first_attempt.letter_grade,
            )
            db.add(attempt)
            db.flush()
            attempts.append(attempt)
            _bump_record_version(db, record)

        return {
            "id": record.id,
            "student_id": record.student_id,
            "course_code": record.course_code,
            "course_title": record.course_title,
            "entry_source": record.entry_source,
            "data_origin": record.data_origin,
            "row_version": record.row_version,
            "attempts": attempts,
        }


def add_attempt_to_record(
    db: Session,
    student_id: str,
    record_id: str,
    payload: AttemptCreateIn,
    expected_record_version: int | None = None,
) -> CourseAttempt:
    with acquire_student_lock(db, student_id):
        record = get_owned_course_record(db, student_id, record_id)
        if (
            expected_record_version is not None
            and expected_record_version != record.row_version
        ):
            raise ProblemDetailError(
                status=409,
                title="Conflict",
                detail=(
                    f"Course record version conflict: expected {expected_record_version}, "
                    f"current is {record.row_version}."
                ),
                code="OPTIMISTIC_LOCK_CONFLICT",
            )

        duplicate = db.scalar(
            select(CourseAttempt).where(
                CourseAttempt.course_record_id == record.id,
                (CourseAttempt.attempt_no == payload.attempt_no)
                | (CourseAttempt.academic_period_id == payload.academic_period_id),
            )
        )
        if duplicate is not None:
            raise ProblemDetailError(
                status=409,
                title="Conflict",
                detail="An attempt with this attempt_no or academic_period_id already exists.",
                code="DUPLICATE_COURSE_ATTEMPT",
            )

        attempt = CourseAttempt(
            student_id=student_id,
            course_record_id=record.id,
            academic_period_id=payload.academic_period_id,
            attempt_no=payload.attempt_no,
            ects=payload.ects,
            grade_state=payload.grade_state,
            letter_grade=payload.letter_grade,
        )
        db.add(attempt)
        db.flush()
        _bump_record_version(db, record)
        return attempt


def update_attempt(
    db: Session,
    student_id: str,
    attempt_id: str,
    payload: AttemptUpdateIn,
) -> CourseAttempt:
    with acquire_student_lock(db, student_id):
        attempt = db.get(CourseAttempt, attempt_id)
        if attempt is None:
            raise ProblemDetailError(
                status=404,
                title="Not Found",
                detail=f"Course attempt '{attempt_id}' was not found.",
                code="COURSE_ATTEMPT_NOT_FOUND",
            )
        if attempt.student_id != student_id:
            raise ProblemDetailError(
                status=403,
                title="Forbidden",
                detail="You do not have access to another student's course attempt.",
                code="OWNERSHIP_VIOLATION",
            )

        if payload.academic_period_id is not None:
            attempt.academic_period_id = payload.academic_period_id
        if payload.ects is not None:
            attempt.ects = payload.ects
        if payload.grade_state is not None:
            attempt.grade_state = payload.grade_state
        if payload.letter_grade is not None:
            attempt.letter_grade = payload.letter_grade

        if attempt.grade_state == "graded" and not attempt.letter_grade:
            raise ProblemDetailError(
                status=422,
                title="Unprocessable Entity",
                detail="letter_grade must be present when grade_state is 'graded'.",
                code="INVALID_GRADE_STATE",
            )
        if attempt.grade_state == "pending":
            attempt.letter_grade = None

        attempt.row_version += 1
        record = db.get(CourseRecord, attempt.course_record_id)
        if record is not None:
            _bump_record_version(db, record)
        db.flush()
        return attempt


def delete_course_record(db: Session, student_id: str, record_id: str) -> None:
    with acquire_student_lock(db, student_id):
        record = get_owned_course_record(db, student_id, record_id)
        db.delete(record)
        db.flush()


def count_student_course_records(db: Session, student_id: str) -> int:
    stmt = (
        select(func.count())
        .select_from(CourseRecord)
        .where(CourseRecord.student_id == student_id)
    )
    return int(db.scalar(stmt) or 0)
