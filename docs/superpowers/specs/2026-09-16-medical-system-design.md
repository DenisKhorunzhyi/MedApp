# Medical Health System Design

## Goal
Build a bachelor-level, production-shaped web system for personal health data management without diagnostic claims. The scope is intentionally limited to laboratory results, blood pressure, pulse, SpO2, temperature, weight, and uploaded medical documents.

## Roles
- PATIENT: manages only their own profile, measurements, laboratory tests, documents, analytics and reports.
- ADMIN: manages users and the laboratory indicator reference catalog and can inspect audit/system metadata.

## Architecture
Modular monolith: React + TypeScript SPA, FastAPI REST backend, PostgreSQL via SQLAlchemy 2, Alembic migrations, local file storage behind a storage service interface, Docker Compose deployment. API boundaries separate auth, patient profile, vitals, laboratory, documents, analytics, reports, admin and audit concerns.

## Data model
users, refresh_tokens, patient_profiles, vital_measurements, lab_indicator_definitions, lab_tests, lab_results, documents, document_extractions, audit_logs.

## Medical safety boundary
The application highlights values outside configured reference ranges and visualizes trends. It does not diagnose disease, recommend treatment, prescribe medication, or replace a clinician. Reference ranges are configurable metadata and may vary by laboratory, age, sex and method.

## Files
PDF/DOCX/TXT/JPG/PNG uploads are stored on disk; metadata and hashes are stored in PostgreSQL. Text extraction supports PyMuPDF, python-docx, plain text, and Tesseract OCR when available. Extracted text is informational and remains linked to the original document.

## UX
Professional information-system layout with sidebar navigation and dense but readable tables/forms. Primary pages: Overview, Measurements, Laboratory, Documents, Analytics, Reports, Profile. Admin pages: Users, Lab reference catalog, Audit. Avoid decorative AI-card layouts.

## Security
PBKDF2 password hashing, JWT access tokens, revocable hashed refresh tokens, role checks, owner checks, upload size/type validation, filename sanitization, audit events for consequential actions.

## Testing
Backend API tests cover authentication, ownership, vitals, labs, documents, analytics and admin authorization. Frontend includes unit-test-ready structure and typed API client. Docker and README provide reproducible startup.
