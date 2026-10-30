from __future__ import annotations

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from vermview.models.base import Base


class NumberSequence(Base):
    __tablename__ = "number_sequences"
    __table_args__ = (
        CheckConstraint("next_value >= 1", name="ck_number_sequences_next_value_positive"),
    )

    name: Mapped[str] = mapped_column(String(50), primary_key=True)
    next_value: Mapped[int] = mapped_column(Integer, nullable=False)
