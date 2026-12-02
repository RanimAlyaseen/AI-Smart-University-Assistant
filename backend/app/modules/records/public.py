from __future__ import annotations

from sqlalchemy.orm import Session

from app.modules.records.service import count_student_course_records, list_student_course_records


def get_student_records_for_calculation(
    db: Session, student_id: str, academic_period_id: str | None = None
) -> list[dict[str, object]]:
    return list_student_course_records(db, student_id, academic_period_id=academic_period_id)


def get_student_record_count(db: Session, student_id: str) -> int:
    return count_student_course_records(db, student_id)
