"""فحوصات جودة البيانات بعد كل seed — حسب قائمة DATA QUALITY في المواصفة الأصلية."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.deal import Deal
from app.models.lead import Lead
from app.models.property import Property
from app.models.task import Task
from app.models.viewing import Viewing


@dataclass
class QualityReport:
    counts: dict[str, int] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.issues

    def print(self) -> None:
        print("\n=== EstateAI — Demo Data Quality Report ===")
        for name, n in self.counts.items():
            print(f"  {name:.<30} {n}")
        if self.passed:
            print("  ✔ No data quality issues found.")
        else:
            print(f"  ✘ {len(self.issues)} issue(s) found:")
            for issue in self.issues:
                print(f"    - {issue}")
        print("=" * 44)


def run_quality_checks(db: Session, counts: dict[str, int]) -> QualityReport:
    report = QualityReport(counts=counts)

    if db.scalar(select(func.count()).select_from(Property).where(Property.price_egp <= 0)):
        report.issues.append("Found properties with non-positive price_egp")

    if db.scalar(select(func.count()).select_from(Property).where(Property.bedrooms < 0)):
        report.issues.append("Found properties with negative bedrooms")

    if db.scalar(
        select(func.count()).select_from(Property).where(Property.floor > Property.total_floors)
    ):
        report.issues.append("Found properties where floor > total_floors")

    # الفحص الحقيقي لسلامة الـ FKs بيضمنه Postgres نفسه (ForeignKeyConstraint)؛
    # هنا فحوصات منطقية إضافية فوق كده:
    bad_budget = (
        select(func.count()).select_from(Lead).where(Lead.budget_min_egp > Lead.budget_max_egp)
    )
    if db.scalar(bad_budget):
        report.issues.append("Found leads where budget_min_egp > budget_max_egp")

    if db.scalar(select(func.count()).select_from(Task).where(Task.due_at.is_(None))):
        report.issues.append("Found tasks with missing due_at")

    closed_won_without_deal = db.scalar(
        select(func.count())
        .select_from(Lead)
        .where(Lead.status == "closed_won")
        .where(~Lead.id.in_(select(Deal.lead_id).where(Deal.stage == "closed_won")))
    )
    if closed_won_without_deal:
        report.issues.append(
            f"{closed_won_without_deal} lead(s) marked closed_won "
            "without a matching closed_won deal"
        )

    orphan_viewings = db.scalar(
        select(func.count())
        .select_from(Viewing)
        .where(
            ~Viewing.lead_id.in_(select(Lead.id)) | ~Viewing.property_id.in_(select(Property.id))
        )
    )
    if orphan_viewings:
        report.issues.append(f"{orphan_viewings} viewing(s) reference a missing lead/property")

    demo_ids = db.execute(select(Property.demo_public_id)).scalars().all()
    if len(demo_ids) != len(set(demo_ids)):
        report.issues.append("Duplicate demo_public_id found among properties")

    return report
