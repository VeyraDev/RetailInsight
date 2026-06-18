from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CleaningTask(Base):
    __tablename__ = "cleaning_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    task_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    before_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    after_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    before_missing: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    after_missing: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    before_quality: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    after_quality: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    result_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    user: Mapped["User"] = relationship(back_populates="cleaning_tasks")
    dataset: Mapped["Dataset"] = relationship(back_populates="cleaning_tasks")
    rules: Mapped[list["CleaningRule"]] = relationship(back_populates="task", cascade="all, delete-orphan")
