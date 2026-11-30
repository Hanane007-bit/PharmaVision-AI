"""PostgreSQL persistence for the medication catalogue."""

import json
import os
from pathlib import Path
from typing import Generator

from sqlalchemy import JSON, DateTime, Integer, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://medcover:medcover@localhost:5432/medcover",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    brand: Mapped[str | None] = mapped_column(String(120), index=True)
    active_ingredient: Mapped[str | None] = mapped_column(String(255), index=True)
    dosage: Mapped[str | None] = mapped_column(String(100))
    form: Mapped[str | None] = mapped_column(String(120))
    category: Mapped[str | None] = mapped_column(String(160), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    detailed_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def as_dict(self, include_id: bool = False) -> dict:
        result = {
            "name": self.name,
            "brand": self.brand or "",
            "active_ingredient": self.active_ingredient or "",
            "dosage": self.dosage or "",
            "form": self.form or "",
            "category": self.category or "",
            "description": self.description or "",
            "keywords": self.keywords or [],
        }
        if self.detailed_info:
            result["detailed_info"] = self.detailed_info
        if include_id:
            result["id"] = self.id
        return result


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_medications(db: Session) -> int:
    """Import the legacy catalogue only when the new catalogue is empty."""
    if db.scalar(select(func.count()).select_from(Medication)):
        return 0

    source = Path(__file__).parent / "data" / "medications.json"
    with source.open(encoding="utf-8") as file:
        medicines = json.load(file)

    for medicine in medicines:
        db.add(Medication(
            name=medicine["name"],
            brand=medicine.get("brand"),
            active_ingredient=medicine.get("active_ingredient"),
            dosage=medicine.get("dosage"),
            form=medicine.get("form"),
            category=medicine.get("category"),
            description=medicine.get("description"),
            keywords=medicine.get("keywords", []),
            detailed_info=medicine.get("detailed_info"),
        ))
    db.commit()
    return len(medicines)


def initialize_database() -> int:
    """Create schema and perform the one-time legacy data import."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        return seed_medications(db)
