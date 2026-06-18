from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    datasets: Mapped[list["Dataset"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    cleaning_tasks: Mapped[list["CleaningTask"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    analysis_tasks: Mapped[list["AnalysisTask"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    charts: Mapped[list["Chart"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    operation_logs: Mapped[list["OperationLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    export_records: Mapped[list["ExportRecord"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    cleaning_templates: Mapped[list["CleaningTemplate"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
