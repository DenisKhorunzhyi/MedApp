# MedScope v3 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade MedScope with broad document recognition, reliable date parsing, extended indicator matching, meaningful control/alerts, six user-facing reports, and rich synthetic demo data.

**Architecture:** Keep the existing FastAPI/PostgreSQL/React modular monolith. Replace catalog-first document parsing with row-first parsing and catalog mapping, add document classification and unknown-analyte review/import, and add report-generation services that read the same persisted medical history used by analytics.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL, PyMuPDF, Tesseract OCR, python-docx, ReportLab, openpyxl, React, TypeScript, TanStack Query, Recharts, Docker Compose.

**Spec:** `docs/superpowers/specs/2026-09-16-medscope-v3-document-intelligence-design.md`

## Global Constraints
- Existing Patient/Admin roles and JWT behavior remain compatible.
- Imported document reference intervals override catalog defaults.
- No diagnosis or treatment generation.
- Unknown analytes are reviewable and can be converted to catalog entries during import.
- Study date must never be inferred from a labeled birth date.
- Demo data is synthetic and clearly marked.

---

### Task 1: Parser regression and broad laboratory row extraction
**Files:** `backend/tests/test_document_parser_v3.py`, `backend/app/services/document_parser.py`, `backend/app/seed.py`
**Interfaces:** `parse_medical_document(text, indicators) -> dict` adds `document_type`, `document_type_label`, `unknown_candidates`, and robust `lab_candidates`.
- [ ] Write tests for the uploaded 35-indicator CBC layout, duplicate percentage/absolute analytes, `< 10` references, and correct order date.
- [ ] Run tests and verify failure on v2 parser.
- [ ] Implement row-first parser, unit-aware catalog mapping, unknown rows, document classifier and date-priority rules.
- [ ] Run parser tests and existing parser tests.

### Task 2: Extended medical catalog and unknown-analyte import
**Files:** `backend/app/seed.py`, `backend/app/schemas.py`, `backend/app/api/documents.py`, `backend/tests/test_document_import_v3.py`
**Interfaces:** document import accepts known `indicator_id` or `raw_name`/`raw_code`/unit/reference fields and creates a safe catalog definition when needed.
- [ ] Write failing API test importing an unknown analyte.
- [ ] Extend catalog to CBC, biochemistry, lipids, liver/kidney, thyroid, hormones, coagulation, urinalysis, vitamins/minerals, inflammatory markers.
- [ ] Implement unknown-analyte catalog creation during confirmed import.
- [ ] Verify import and legacy tests.

### Task 3: Document analysis metadata and non-lab recognition
**Files:** `backend/app/models.py`, `backend/alembic/versions/0003_document_intelligence.py`, `backend/app/api/documents.py`, `frontend/src/shared/types.ts`, `frontend/src/pages/DocumentsPage.tsx`, `backend/tests/test_document_classification_v3.py`
**Interfaces:** DocumentAnalysis exposes `document_type`, `document_type_label`, `unknown_candidates` and summary counts.
- [ ] Write failing classification/API tests.
- [ ] Add migration/model fields and payloads.
- [ ] Update Documents UI to show type, extracted/recognized counts, deviations, unknown rows, import state and non-lab text-review behavior.
- [ ] Verify backend tests and TypeScript build.

### Task 4: Indicator control / alerts redesign
**Files:** `backend/app/api/alerts.py`, `backend/app/services/alerts.py`, `frontend/src/pages/AlertsPage.tsx`, `frontend/src/styles.css`, `backend/tests/test_alerts_v3.py`
**Interfaces:** `/alerts/summary` returns counts by deviation/trend/review; alert payload includes source test metadata/value/reference when available.
- [ ] Write failing tests for summary and enriched alert source data.
- [ ] Implement enriched API.
- [ ] Replace unread-centric UI with Control page, tabs, counts, meaningful empty state and source navigation.
- [ ] Verify tests/build.

### Task 5: Reporting suite
**Files:** `backend/app/services/reports.py`, `backend/app/api/reports.py`, `backend/requirements.txt`, `frontend/src/pages/ReportsPage.tsx`, `frontend/src/styles.css`, `backend/tests/test_reports_v3.py`
**Interfaces:** PDF endpoints for summary/lab dynamics/vitals/alerts/history; XLSX endpoint for analytical workbook; CSV remains raw semicolon export.
- [ ] Write failing endpoint tests for content types, filenames and workbook sheet names.
- [ ] Implement ReportLab PDFs and openpyxl workbook with charts/tables where appropriate.
- [ ] Update reports UI to six clear report choices plus raw CSV secondary action.
- [ ] Verify tests/build.

### Task 6: Rich synthetic demo dataset
**Files:** `backend/app/seed.py`, `backend/tests/test_seed_v3.py`, `docs/DEMO.md`, `README.md`
**Interfaces:** demo patient has >= 6 lab tests spanning multiple categories and enough repeated indicators to produce trends/alerts; vitals span multiple dates.
- [ ] Write failing seed-content test.
- [ ] Seed six synthetic lab panels and extended vitals, then regenerate alerts.
- [ ] Update demo instructions and credentials.
- [ ] Verify seed test and full backend suite.

### Task 7: Final integration and packaging
**Files:** project-wide documentation and ZIP artifact.
- [ ] Run full backend pytest suite.
- [ ] Run frontend npm install/build if environment permits; otherwise run TypeScript/compiler validation available in environment and report limitation.
- [ ] Validate Python syntax and Alembic head.
- [ ] Validate ZIP with `unzip -t`.
- [ ] Package `MedScope_Bachelor_v3_Complete.zip`.
