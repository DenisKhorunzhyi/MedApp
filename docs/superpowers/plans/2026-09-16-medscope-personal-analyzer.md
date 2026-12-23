# MedScope Personal Medical Analyzer v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade MedScope into a document-first personal medical data analyzer with reviewable extraction, structured imports, reference-range alerts, longitudinal laboratory trends and a clearer patient workflow.

**Architecture:** Preserve the React/FastAPI/PostgreSQL modular monolith. Add document-analysis and alert services behind REST endpoints and expose them through existing patient/admin interfaces.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL, PyMuPDF, Tesseract OCR, React 19, TypeScript, TanStack Query, Recharts, Docker Compose, Nginx.

**Spec:** `docs/superpowers/specs/2026-09-16-medscope-personal-analyzer-design.md`

## Global Constraints
- No diagnosis or treatment recommendations.
- Parsed medical values require explicit patient confirmation before import.
- Document-provided ranges override catalog defaults for that imported result.
- `marked` severity is used only when an administrator explicitly configures a marked threshold.
- Default external ports are frontend 8081 and backend 8001.

---

### Task 1: Extend persistence model and migrations
**Files:** backend/app/models.py, backend/app/schemas.py, backend/alembic/versions/0002_analyzer.py
**Produces:** `DocumentAnalysis`, `Alert`, indicator aliases/marked thresholds and API schemas.
- [ ] Add failing model/schema tests through API expectations.
- [ ] Add fields/tables and migration.
- [ ] Run backend tests.

### Task 2: Implement document extraction and parsing
**Files:** backend/app/services/files.py, backend/app/services/document_parser.py, backend/tests/test_document_parser.py
**Produces:** `parse_medical_document()` plus scanned-PDF OCR fallback.
- [ ] Write parser tests using representative laboratory text.
- [ ] Verify tests fail.
- [ ] Implement aliases, range parsing, date parsing and vital parsing.
- [ ] Verify parser tests pass.

### Task 3: Implement alert and trend engine
**Files:** backend/app/services/alerts.py, backend/tests/test_alerts.py
**Produces:** range severity, alert generation, 3-point directional trend detection.
- [ ] Write failing tests for attention, marked and trend behavior.
- [ ] Implement minimal engine.
- [ ] Verify tests pass.

### Task 4: Connect document upload → review → import
**Files:** backend/app/api/documents.py, backend/app/api/labs.py, backend/app/api/alerts.py, backend/app/main.py, backend/tests/test_document_import.py
**Produces:** analysis/reanalyze/import endpoints and patient alert endpoints.
- [ ] Write end-to-end API test for upload, review, import and alerts.
- [ ] Implement endpoints and ownership/idempotency checks.
- [ ] Verify test and full backend suite.

### Task 5: Expand analytics and seed catalog
**Files:** backend/app/api/analytics.py, backend/app/seed.py, backend/tests/test_analytics_v2.py
**Produces:** alert summary, lab series and expanded indicator aliases.
- [ ] Add failing analytics expectations.
- [ ] Add lab-series aggregation and recent-change payload.
- [ ] Expand seeded lab indicators.
- [ ] Run full backend suite.

### Task 6: Rework patient UI around the new workflow
**Files:** frontend/src/shared/types.ts, frontend/src/app/AppShell.tsx, frontend/src/app/router.tsx, frontend/src/pages/DashboardPage.tsx, frontend/src/pages/DocumentsPage.tsx, frontend/src/pages/LabsPage.tsx, frontend/src/pages/AnalyticsPage.tsx, frontend/src/pages/AlertsPage.tsx, frontend/src/styles.css
**Produces:** document review/import UI, alert center, dashboard summary and lab-trend chart.
- [ ] Add types and API state handling.
- [ ] Implement document review/import screen.
- [ ] Implement alert center and dashboard changes.
- [ ] Implement laboratory history and selectable lab analytics.
- [ ] Run TypeScript/Vite build.

### Task 7: Admin configuration, docs and deployment
**Files:** frontend/src/pages/admin/IndicatorsPage.tsx, docker-compose.yml, README.md, PROJECT.md, docs/API.md, docs/DEMO.md, demo/Test_Medical_Lab_Report_Ivanenko.pdf
**Produces:** configurable aliases/marked thresholds, updated ports, demo workflow and sample file.
- [ ] Update admin indicator editor.
- [ ] Update Docker ports/CORS and project docs.
- [ ] Add sample report.
- [ ] Run backend tests and frontend build.
- [ ] Package archive and verify archive integrity.
