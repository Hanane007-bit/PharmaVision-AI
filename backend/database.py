"""PostgreSQL persistence for the medication catalogue."""

import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Generator

from sqlalchemy import Boolean, JSON, DateTime, Float, ForeignKey, Integer, String, Text, create_engine, func, inspect, select, text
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


class User(Base):
    """Application account. Medical data is deliberately kept in a separate profile."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20), default="user", server_default="user", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", index=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class HealthProfile(Base):
    """User-declared data, intended for future safety checks—not medical diagnosis."""
    __tablename__ = "health_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    birth_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    biological_sex: Mapped[str | None] = mapped_column(String(20), nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    allergies: Mapped[list] = mapped_column(JSON, default=list)
    medical_history: Mapped[list] = mapped_column(JSON, default=list)
    family_history: Mapped[list] = mapped_column(JSON, default=list)
    chronic_conditions: Mapped[list] = mapped_column(JSON, default=list)
    current_treatments: Mapped[list] = mapped_column(JSON, default=list)
    pregnancy_or_breastfeeding: Mapped[str | None] = mapped_column(String(30), nullable=True)
    kidney_impairment: Mapped[bool] = mapped_column(default=False)
    liver_impairment: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def as_dict(self) -> dict:
        return {
            "birth_date": self.birth_date,
            "biological_sex": self.biological_sex,
            "weight_kg": self.weight_kg,
            "height_cm": self.height_cm,
            "allergies": self.allergies or [],
            "medical_history": self.medical_history or [],
            "family_history": self.family_history or [],
            "chronic_conditions": self.chronic_conditions or [],
            "current_treatments": self.current_treatments or [],
            "pregnancy_or_breastfeeding": self.pregnancy_or_breastfeeding,
            "kidney_impairment": self.kidney_impairment,
            "liver_impairment": self.liver_impairment,
        }


class Prescription(Base):
    """A user-imported prescription and its unverified extraction result."""
    __tablename__ = "prescriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    source_type: Mapped[str] = mapped_column(String(20), default="text")
    source_text: Mapped[str] = mapped_column(Text)
    extracted_items: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "source_type": self.source_type,
            "source_text": self.source_text,
            "items": self.extracted_items or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ActiveTreatment(Base):
    """A confirmed user treatment; imported prescription items are not active by default."""
    __tablename__ = "active_treatments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    prescription_id: Mapped[int | None] = mapped_column(ForeignKey("prescriptions.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(255))
    active_ingredient: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dosage: Mapped[str | None] = mapped_column(String(120), nullable=True)
    frequency: Mapped[str | None] = mapped_column(String(180), nullable=True)
    start_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    end_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def as_dict(self) -> dict:
        return {field: getattr(self, field) for field in (
            "id", "prescription_id", "name", "active_ingredient", "dosage", "frequency",
            "start_date", "end_date", "notes", "status",
        )}


class AnalysisEvent(Base):
    """Minimal, non-sensitive telemetry for the administrator dashboard."""
    __tablename__ = "analysis_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    source_type: Mapped[str] = mapped_column(String(20), default="text", index=True)
    recognized: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class AuditLog(Base):
    """Administrative actions, deliberately without passwords or health data."""
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(80), index=True)
    target: Mapped[str | None] = mapped_column(String(255), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)


class MedicationReminder(Base):
    """A user-managed schedule; sending notifications is handled by the client."""
    __tablename__ = "medication_reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    treatment_id: Mapped[int | None] = mapped_column(ForeignKey("active_treatments.id", ondelete="SET NULL"), nullable=True)
    medication_name: Mapped[str] = mapped_column(String(255))
    time_of_day: Mapped[str] = mapped_column(String(5))
    days: Mapped[list] = mapped_column(JSON, default=list)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[object] = mapped_column(DateTime(timezone=True), server_default=func.now())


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


def migrate_users_schema() -> None:
    """Add role-based access control to databases created before user roles."""
    if engine.dialect.name != "postgresql":
        return
    columns = {column["name"] for column in inspect(engine).get_columns("users")}
    if "role" not in columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE users ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'user'"
            ))
            connection.execute(text("CREATE INDEX IF NOT EXISTS ix_users_role ON users (role)"))
    if "is_active" not in columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE"
            ))
            connection.execute(text("CREATE INDEX IF NOT EXISTS ix_users_is_active ON users (is_active)"))


def migrate_health_profiles_schema() -> None:
    """Add declared family health history without changing existing profile data."""
    if engine.dialect.name != "postgresql" or "health_profiles" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("health_profiles")}
    if "family_history" not in columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE health_profiles ADD COLUMN family_history JSON NOT NULL DEFAULT '[]'::json"))


def migrate_analysis_events_schema() -> None:
    """Add personal analysis ownership to databases created before history existed."""
    if engine.dialect.name != "postgresql" or "analysis_events" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("analysis_events")}
    if "user_id" not in columns:
        with engine.begin() as connection:
            connection.execute(text(
                "ALTER TABLE analysis_events ADD COLUMN user_id INTEGER REFERENCES users(id) ON DELETE SET NULL"
            ))
            connection.execute(text("CREATE INDEX IF NOT EXISTS ix_analysis_events_user_id ON analysis_events (user_id)"))


def initialize_database() -> int:
    """Create or upgrade schema and perform the one-time legacy data import."""
    Base.metadata.create_all(bind=engine)
    migrate_medications_schema()
    migrate_users_schema()
    migrate_health_profiles_schema()
    migrate_analysis_events_schema()
    with SessionLocal() as db:
        return seed_medications(db)
