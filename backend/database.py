"""PostgreSQL persistence for the medication catalogue."""

import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Generator

from sqlalchemy import JSON, DateTime, Float, Integer, String, Text, create_engine, func, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://medcover:medcover@localhost:5432/medcover",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def make_product_key(
    name: str,
    dosage: str | None = None,
    form: str | None = None,
    presentation: str | None = None,
    active_ingredient: str | None = None,
) -> str:
    """Build a stable identifier for a specific medicine presentation."""
    parts = [name, dosage or "", form or "", presentation or "", active_ingredient or ""]
    value = " ".join(parts).strip()
    normalized = unicodedata.normalize("NFKD", value)
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-") or "medicament"
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:8]
    return f"{slug[:220].rstrip('-')}-{digest}"


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # A commercial name has several strengths and presentations. product_key,
    # rather than name, identifies one catalogue record.
    product_key: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    brand: Mapped[str | None] = mapped_column(String(120), index=True)
    active_ingredient: Mapped[str | None] = mapped_column(String(255), index=True)
    dosage: Mapped[str | None] = mapped_column(String(100))
    form: Mapped[str | None] = mapped_column(String(120))
    category: Mapped[str | None] = mapped_column(String(160), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    detailed_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    presentation: Mapped[str | None] = mapped_column(Text)
    ppv: Mapped[float | None] = mapped_column(Float)
    ph: Mapped[float | None] = mapped_column(Float)
    price_currency: Mapped[str | None] = mapped_column(String(8))
    commercialization_status: Mapped[str | None] = mapped_column(String(80), index=True)
    source: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[object] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def as_dict(self, include_id: bool = False) -> dict:
        result = {
            "product_key": self.product_key,
            "name": self.name,
            "brand": self.brand,
            "active_ingredient": self.active_ingredient,
            "dosage": self.dosage,
            "form": self.form,
            "presentation": self.presentation,
            "category": self.category,
            "description": self.description,
            "keywords": self.keywords or [],
            "ppv": self.ppv,
            "ph": self.ph,
            "price_currency": self.price_currency,
            "commercialization_status": self.commercialization_status,
            "source": self.source,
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
            product_key=make_product_key(
                medicine["name"], medicine.get("dosage"), medicine.get("form"),
                medicine.get("presentation"), medicine.get("active_ingredient"),
            ),
            brand=medicine.get("brand"),
            active_ingredient=medicine.get("active_ingredient"),
            dosage=medicine.get("dosage"),
            form=medicine.get("form"),
            category=medicine.get("category"),
            description=medicine.get("description"),
            keywords=medicine.get("keywords", []),
            detailed_info=medicine.get("detailed_info"),
            presentation=medicine.get("presentation"),
            ppv=medicine.get("ppv"),
            ph=medicine.get("ph"),
            price_currency=medicine.get("price_currency"),
            commercialization_status=medicine.get("commercialization_status"),
            source=medicine.get("source"),
        ))
    db.commit()
    return len(medicines)


def migrate_medications_schema() -> None:
    """Upgrade databases created before AMMPS catalogue support.

    This is intentionally additive, except for removing the old unique-name
    constraint: names must repeat for different strengths and pack sizes.
    """
    if engine.dialect.name != "postgresql":
        return
    columns = {column["name"] for column in inspect(engine).get_columns("medications")}
    additions = {
        "product_key": "VARCHAR(255)", "presentation": "TEXT", "ppv": "DOUBLE PRECISION",
        "ph": "DOUBLE PRECISION", "price_currency": "VARCHAR(8)",
        "commercialization_status": "VARCHAR(80)", "source": "JSON",
    }
    with engine.begin() as connection:
        for name, definition in additions.items():
            if name not in columns:
                connection.execute(text(f"ALTER TABLE medications ADD COLUMN {name} {definition}"))
        # Older SQLAlchemy schemas may have created either a constraint or an
        # explicitly named unique index for Medication.name.
        connection.execute(text("ALTER TABLE medications DROP CONSTRAINT IF EXISTS medications_name_key"))
        connection.execute(text("DROP INDEX IF EXISTS ix_medications_name"))

    with SessionLocal() as db:
        for medicine in db.scalars(select(Medication).where(Medication.product_key.is_(None))):
            medicine.product_key = make_product_key(
                medicine.name, medicine.dosage, medicine.form,
                medicine.presentation, medicine.active_ingredient,
            )
        db.commit()
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE UNIQUE INDEX IF NOT EXISTS ix_medications_product_key_unique "
            "ON medications (product_key)"
        ))


def initialize_database() -> int:
    """Create or upgrade schema and perform the one-time legacy data import."""
    Base.metadata.create_all(bind=engine)
    migrate_medications_schema()
    with SessionLocal() as db:
        return seed_medications(db)
