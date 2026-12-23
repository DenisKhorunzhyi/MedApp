from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(20), default='PATIENT', index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    profile = relationship('PatientProfile', back_populates='user', uselist=False, cascade='all, delete-orphan')


class RefreshToken(Base):
    __tablename__ = 'refresh_tokens'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class PatientProfile(Base):
    __tablename__ = 'patient_profiles'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100), default='')
    last_name: Mapped[str] = mapped_column(String(100), default='')
    birth_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    sex: Mapped[str | None] = mapped_column(String(20), nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    user = relationship('User', back_populates='profile')


class VitalMeasurement(Base):
    __tablename__ = 'vital_measurements'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey('documents.id', ondelete='SET NULL'), nullable=True, index=True)
    measured_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    systolic: Mapped[int | None] = mapped_column(Integer, nullable=True)
    diastolic: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pulse: Mapped[int | None] = mapped_column(Integer, nullable=True)
    spo2: Mapped[int | None] = mapped_column(Integer, nullable=True)
    temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)


class LabIndicatorDefinition(Base):
    __tablename__ = 'lab_indicator_definitions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    category: Mapped[str] = mapped_column(String(120), default='Загальні')
    unit: Mapped[str] = mapped_column(String(50), default='')
    ref_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    ref_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    aliases: Mapped[list] = mapped_column(JSON, default=list)
    marked_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    marked_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class LabTest(Base):
    __tablename__ = 'lab_tests'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    source_document_id: Mapped[int | None] = mapped_column(ForeignKey('documents.id', ondelete='SET NULL'), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255))
    lab_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    results = relationship('LabResult', back_populates='test', cascade='all, delete-orphan', lazy='selectin')


class LabResult(Base):
    __tablename__ = 'lab_results'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lab_test_id: Mapped[int] = mapped_column(ForeignKey('lab_tests.id', ondelete='CASCADE'), index=True)
    indicator_id: Mapped[int] = mapped_column(ForeignKey('lab_indicator_definitions.id'), index=True)
    value: Mapped[float] = mapped_column(Float)
    unit_override: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ref_min_override: Mapped[float | None] = mapped_column(Float, nullable=True)
    ref_max_override: Mapped[float | None] = mapped_column(Float, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    test = relationship('LabTest', back_populates='results')
    indicator = relationship('LabIndicatorDefinition', lazy='joined')


class Document(Base):
    __tablename__ = 'documents'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    original_name: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    category: Mapped[str] = mapped_column(String(60), default='other')
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    extraction = relationship('DocumentExtraction', back_populates='document', uselist=False, cascade='all, delete-orphan', lazy='selectin')
    analysis = relationship('DocumentAnalysis', back_populates='document', uselist=False, cascade='all, delete-orphan', lazy='selectin', foreign_keys='DocumentAnalysis.document_id')


class DocumentExtraction(Base):
    __tablename__ = 'document_extractions'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey('documents.id', ondelete='CASCADE'), unique=True, index=True)
    text: Mapped[str] = mapped_column(Text, default='')
    status: Mapped[str] = mapped_column(String(30), default='pending')
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    document = relationship('Document', back_populates='extraction')


class DocumentAnalysis(Base):
    __tablename__ = 'document_analyses'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey('documents.id', ondelete='CASCADE'), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default='pending', index=True)
    report_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    lab_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    collected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    document_type: Mapped[str | None] = mapped_column(String(60), nullable=True, index=True)
    document_type_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    lab_candidates: Mapped[list] = mapped_column(JSON, default=list)
    unknown_candidates: Mapped[list] = mapped_column(JSON, default=list)
    vital_candidates: Mapped[dict] = mapped_column(JSON, default=dict)
    warnings_count: Mapped[int] = mapped_column(Integer, default=0)
    imported_lab_test_id: Mapped[int | None] = mapped_column(ForeignKey('lab_tests.id', ondelete='SET NULL'), nullable=True)
    imported_vital_id: Mapped[int | None] = mapped_column(ForeignKey('vital_measurements.id', ondelete='SET NULL'), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, onupdate=now_utc)
    document = relationship('Document', back_populates='analysis', foreign_keys=[document_id])


class Alert(Base):
    __tablename__ = 'alerts'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), index=True)
    kind: Mapped[str] = mapped_column(String(40), index=True)
    severity: Mapped[str] = mapped_column(String(30), index=True)
    title: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    source_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    indicator_id: Mapped[int | None] = mapped_column(ForeignKey('lab_indicator_definitions.id', ondelete='SET NULL'), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)


class AuditLog(Base):
    __tablename__ = 'audit_logs'
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    entity_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, index=True)
