"""
هرمية مواقع الإسكندرية: منطقة عامة (zone) → حي (neighborhood).
مُقادة بالكامل من قاعدة البيانات — لا توجد أسماء أحياء مكتوبة (hardcoded) في أي مكان آخر
بالتطبيق؛ أي كود يحتاج قائمة الأحياء يستعلم من جدول locations.
"""

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name_ar: Mapped[str] = mapped_column(String(120), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)

    # NULL يعني "منطقة رئيسية" (zone)، وإلا فهو حي تابع لمنطقة (neighborhood)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )

    # وسم توضيحي بسيط للتفرقة بين مستويين فقط في هذه المرحلة: zone / neighborhood
    level: Mapped[str] = mapped_column(String(20), nullable=False, default="neighborhood")

    is_coastal: Mapped[bool] = mapped_column(Boolean, default=False)  # قرب البحر (سي فيو محتمل)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    parent: Mapped["Location | None"] = relationship(remote_side=[id], backref="children")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Location {self.name_en}>"
