# Medical Health System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a runnable bachelor-level Patient + Admin health web application with real persistence, files, analytics, API and Docker deployment.

**Architecture:** Modular FastAPI monolith with PostgreSQL/SQLAlchemy/Alembic, local file storage abstraction and React/TypeScript SPA. Patient ownership is enforced in services/routes; admin operations are role-protected.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, PyJWT, PyMuPDF, python-docx, Tesseract OCR, React 19, TypeScript, Vite, React Router, TanStack Query, Recharts, Docker Compose, Nginx.

**Spec:** `docs/superpowers/specs/2026-09-16-medical-system-design.md`

## Global Constraints
- Roles are PATIENT and ADMIN only.
- No disease diagnosis, treatment advice or medication recommendations.
- Scope is labs, blood pressure, pulse, SpO2, temperature, weight and medical documents.
- Patient data is owner-scoped on the backend.
- REST API is the only frontend/backend integration surface.

---

### Task 1: Backend foundation and authentication
**Files:** backend/app/core/*, backend/app/db/*, backend/app/models.py, backend/app/api/auth.py, backend/tests/test_auth.py
- [ ] Write failing registration/login/me authorization tests.
- [ ] Run tests and confirm failure because auth endpoints are missing.
- [ ] Implement config, database session, password hashing, JWT access/refresh tokens, User/PatientProfile models and auth routes.
- [ ] Run auth tests and confirm pass.

### Task 2: Patient profile and vital measurements
**Files:** backend/app/api/profile.py, backend/app/api/vitals.py, backend/tests/test_vitals.py
- [ ] Write failing profile/vitals ownership tests.
- [ ] Run tests and confirm failure.
- [ ] Implement profile update, vital create/list/delete and range validation.
- [ ] Run tests and confirm pass.

### Task 3: Laboratory catalog and patient laboratory tests
**Files:** backend/app/api/labs.py, backend/app/api/admin.py, backend/tests/test_labs.py
- [ ] Write failing lab result/reference-range/admin-permission tests.
- [ ] Run tests and confirm failure.
- [ ] Implement indicator catalog, patient lab tests/results, abnormal status computation and admin CRUD.
- [ ] Run tests and confirm pass.

### Task 4: Medical document storage and extraction
**Files:** backend/app/services/files.py, backend/app/api/documents.py, backend/tests/test_documents.py
- [ ] Write failing upload/list/delete/ownership tests.
- [ ] Run tests and confirm failure.
- [ ] Implement safe local storage, SHA-256 metadata, PDF/DOCX/TXT/image extraction and API routes.
- [ ] Run tests and confirm pass.

### Task 5: Analytics, reports and audit
**Files:** backend/app/api/analytics.py, backend/app/api/reports.py, backend/app/services/audit.py, backend/tests/test_analytics.py
- [ ] Write failing summary/trend/report tests.
- [ ] Run tests and confirm failure.
- [ ] Implement latest measurements, trend series, abnormal lab summary, CSV export and audit logging.
- [ ] Run tests and confirm pass.

### Task 6: Database migrations, seed data and Docker backend
**Files:** backend/alembic/*, backend/app/seed.py, backend/Dockerfile, docker-compose.yml, .env.example
- [ ] Add migration and seed smoke test.
- [ ] Implement initial migration and deterministic admin/patient + lab catalog seed.
- [ ] Verify migration/seed commands.

### Task 7: Frontend application shell and authentication
**Files:** frontend/src/app/*, frontend/src/pages/LoginPage.tsx, frontend/src/shared/api.ts, frontend/src/styles.css
- [ ] Create typed API client and auth state.
- [ ] Build professional sidebar shell and protected routing.
- [ ] Implement login/logout and session restoration.

### Task 8: Patient pages
**Files:** frontend/src/pages/{Dashboard,Vitals,Labs,Documents,Analytics,Reports,Profile}Page.tsx
- [ ] Implement measurement forms/tables and charts.
- [ ] Implement lab entry and result status UI.
- [ ] Implement file upload/document list/extracted-text display.
- [ ] Implement dashboard, analytics, CSV report and profile editor.

### Task 9: Admin pages
**Files:** frontend/src/pages/admin/{Users,Indicators,Audit}Page.tsx
- [ ] Implement user management list/state toggle.
- [ ] Implement laboratory reference catalog CRUD.
- [ ] Implement audit log viewer.

### Task 10: Verification and packaging
**Files:** README.md, docs/API.md, tests
- [ ] Run full backend test suite.
- [ ] Validate Python syntax and frontend configuration.
- [ ] Document startup, credentials, safety boundary and API routes.
- [ ] Create ZIP archive excluding secrets, caches and build artifacts.
