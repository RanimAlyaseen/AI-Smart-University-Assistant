from __future__ import annotations

from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.orm_base import Base
from app.modules.calculation.service import calculate_student_gpa, evaluate_student_graduation
from app.modules.records.schemas import AttemptCreateIn, CourseRecordCreateIn
from app.modules.records.service import create_course_record
from app.modules.reference.models import AcademicPeriod, CurriculumCourse, GradeDefinition
from app.modules.reference.schemas import ReferenceVersionCreateIn
from app.modules.reference.service import create_draft_version, transition_version_status


def test_gpa_and_graduation_evaluation():
    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, future=True)

    with SessionLocal() as db:
        period = AcademicPeriod(academic_year="2026-2027", term="fall")
        db.add(period)

        scheme_draft = create_draft_version(
            db,
            ReferenceVersionCreateIn(
                kind="grading_scheme",
                reference_key="ISU-GRADING",
                version_label="v1.0",
            ),
            actor_id="admin-1",
        )
        transition_version_status(db, scheme_draft.id, "verified", actor_id="admin-1")
        scheme_pub = transition_version_status(db, scheme_draft.id, "published", actor_id="admin-1")

        db.add(
            GradeDefinition(
                reference_version_id=scheme_pub.id,
                letter_code="AA",
                description="High Distinction",
                coefficient=Decimal("4.00"),
                coefficient_status="verified",
                gpa_inclusion="included",
                gpa_inclusion_status="verified",
                completion_classification="passed",
                completion_classification_status="verified",
                earned_credit="eligible",
                earned_credit_status="verified",
                source_ref="ISU-GRADING-V1",
            )
        )

        curr_draft = create_draft_version(
            db,
            ReferenceVersionCreateIn(
                kind="curriculum",
                reference_key="SE-0911001",
                version_label="v1.0",
            ),
            actor_id="admin-1",
        )
        transition_version_status(db, curr_draft.id, "verified", actor_id="admin-1")
        curr_pub = transition_version_status(db, curr_draft.id, "published", actor_id="admin-1")

        db.add(
            CurriculumCourse(
                reference_version_id=curr_pub.id,
                course_code="COMP301",
                title="Machine Learning",
                ects=Decimal("6.0"),
                recommended_semester=5,
                course_type="compulsory",
            )
        )
        db.commit()

        create_course_record(
            db,
            "student-1",
            CourseRecordCreateIn(
                course_code="COMP301",
                course_title="Machine Learning",
                entry_source="catalogue",
                first_attempt=AttemptCreateIn(
                    academic_period_id=period.id,
                    attempt_no=1,
                    ects=Decimal("6.0"),
                    grade_state="graded",
                    letter_grade="AA",
                ),
            ),
        )

        gpa_res = calculate_student_gpa(db, "student-1")
        assert gpa_res.gpa == Decimal("4.00")
        assert gpa_res.earned_ects == Decimal("6.0")
        assert gpa_res.completeness_status == "complete"

        grad_res = evaluate_student_graduation(db, "student-1", curriculum_version_id=curr_pub.id)
        assert grad_res.graduation_status == "eligible"
        assert grad_res.required_total_ects == Decimal("6.0")
