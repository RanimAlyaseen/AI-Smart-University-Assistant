from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.http_contract import ProblemDetailError
from app.core.student_lock import acquire_student_lock
from app.modules.planner.models import StudyPlan, StudySession
from app.modules.planner.schemas import StudyPlanCreateIn, StudySessionCreateIn


def _plan_with_sessions(db: Session, plan: StudyPlan) -> dict[str, object]:
    stmt = (
        select(StudySession)
        .where(StudySession.study_plan_id == plan.id, StudySession.student_id == plan.student_id)
        .order_by(StudySession.session_date, StudySession.start_time)
    )
    sessions = list(db.scalars(stmt).all())
    return {
        "id": plan.id,
        "student_id": plan.student_id,
        "academic_period_id": plan.academic_period_id,
        "title": plan.title,
        "start_date": plan.start_date,
        "end_date": plan.end_date,
        "status": plan.status,
        "saved_at": plan.saved_at,
        "row_version": plan.row_version,
        "sessions": sessions,
    }


def list_study_plans(db: Session, student_id: str) -> list[dict[str, object]]:
    stmt = (
        select(StudyPlan)
        .where(StudyPlan.student_id == student_id)
        .order_by(StudyPlan.start_date.desc())
    )
    return [_plan_with_sessions(db, p) for p in db.scalars(stmt).all()]


def create_study_plan(
    db: Session, student_id: str, payload: StudyPlanCreateIn
) -> dict[str, object]:
    with acquire_student_lock(db, student_id):
        plan = StudyPlan(
            student_id=student_id,
            academic_period_id=payload.academic_period_id,
            title=payload.title,
            start_date=payload.start_date,
            end_date=payload.end_date,
            status="draft",
        )
        db.add(plan)
        db.flush()
        return _plan_with_sessions(db, plan)


def add_study_session(
    db: Session, student_id: str, plan_id: str, payload: StudySessionCreateIn
) -> StudySession:
    with acquire_student_lock(db, student_id):
        plan = db.get(StudyPlan, plan_id)
        if plan is None:
            raise ProblemDetailError(
                status=404,
                title="Not Found",
                detail=f"Study plan '{plan_id}' was not found.",
                code="STUDY_PLAN_NOT_FOUND",
            )
        if plan.student_id != student_id:
            raise ProblemDetailError(
                status=403,
                title="Forbidden",
                detail="You cannot modify another student's study plan.",
                code="OWNERSHIP_VIOLATION",
            )

        existing_sessions = list(
            db.scalars(
                select(StudySession).where(
                    StudySession.study_plan_id == plan.id,
                    StudySession.session_date == payload.session_date,
                )
            ).all()
        )
        for existing in existing_sessions:
            if existing.start_time < payload.end_time and payload.start_time < existing.end_time:
                raise ProblemDetailError(
                    status=409,
                    title="Conflict",
                    detail="Study session overlaps with an existing session in this plan.",
                    code="STUDY_SESSION_OVERLAP",
                )

        session = StudySession(
            student_id=student_id,
            study_plan_id=plan.id,
            course_record_id=payload.course_record_id,
            session_date=payload.session_date,
            start_time=payload.start_time,
            end_time=payload.end_time,
            activity=payload.activity,
            origin=payload.origin,
        )
        db.add(session)
        plan.row_version += 1
        db.flush()
        return session


def save_study_plan(db: Session, student_id: str, plan_id: str) -> dict[str, object]:
    with acquire_student_lock(db, student_id):
        plan = db.get(StudyPlan, plan_id)
        if plan is None:
            raise ProblemDetailError(
                status=404,
                title="Not Found",
                detail=f"Study plan '{plan_id}' was not found.",
                code="STUDY_PLAN_NOT_FOUND",
            )
        if plan.student_id != student_id:
            raise ProblemDetailError(
                status=403,
                title="Forbidden",
                detail="You cannot save another student's study plan.",
                code="OWNERSHIP_VIOLATION",
            )

        saved_plans = list(
            db.scalars(
                select(StudyPlan).where(
                    StudyPlan.student_id == student_id,
                    StudyPlan.status == "saved",
                    StudyPlan.id != plan.id,
                )
            ).all()
        )
        for other in saved_plans:
            if plan.start_date <= other.end_date and other.start_date <= plan.end_date:
                raise ProblemDetailError(
                    status=409,
                    title="Conflict",
                    detail="Saved study plans for a student must not overlap in dates.",
                    code="OVERLAPPING_SAVED_PLAN",
                )

        plan.status = "saved"
        plan.saved_at = datetime.now(UTC)
        plan.row_version += 1
        db.flush()
        return _plan_with_sessions(db, plan)
