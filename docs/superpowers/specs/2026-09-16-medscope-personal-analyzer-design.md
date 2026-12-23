# MedScope Personal Medical Analyzer v2 — Design

## Goal
Transform MedScope from a passive health-data repository into a personal medical data analyzer that turns uploaded laboratory reports and manually entered measurements into a structured timeline, highlights values outside reference intervals, detects simple longitudinal trends, and gives the user a clear review workflow before any extracted data is saved.

## Product principle
The system does not diagnose disease or prescribe treatment. It reports factual relationships between saved values and configured/reference ranges, shows changes over time, and labels automatically extracted information as requiring user review before import.

## Primary workflow
1. A patient uploads a PDF, DOCX, TXT, JPG or PNG medical document.
2. The backend extracts text. For scanned PDFs, if embedded text is insufficient, pages are rendered and passed through Tesseract OCR.
3. If the document category is `lab_report`, the extraction service parses likely laboratory results and vital measurements.
4. The patient opens a review screen, corrects or deselects extracted rows, and confirms the import.
5. Confirmed laboratory values become a `LabTest`; confirmed vital values become a `VitalMeasurement`.
6. The system compares laboratory values to the report-specific reference range when supplied, otherwise to the indicator definition.
7. Range alerts and optional configured marked-deviation alerts are generated. After enough historical values exist, the system may create a neutral trend alert for three consecutive increases or decreases.
8. The dashboard, alert center, laboratory history and analytics are updated immediately.

## Architecture
Keep the existing modular monolith: React + TypeScript SPA behind Nginx, FastAPI backend, PostgreSQL, SQLAlchemy, Alembic and Docker Compose. Add focused backend services for document parsing and alert generation rather than introducing microservices.

## Data model changes
- Extend `LabIndicatorDefinition` with aliases and optional marked-deviation thresholds.
- Add `DocumentAnalysis` for reviewable parsed document state, candidates and import linkage.
- Add `Alert` for range/trend notifications and read state.
- Keep original documents and extracted text unchanged for traceability.

## Alert rules
- `normal`: value is within its active reference interval.
- `attention`: value is below or above a reference interval.
- `marked`: value crosses an administrator-configured marked low/high threshold. If no marked threshold is configured, no automatic marked classification is invented.
- `trend`: at least three chronological values for the same laboratory indicator move strictly upward or strictly downward. The alert describes direction only and does not claim clinical deterioration or improvement.

## Document parsing
- Prefer document-provided reference ranges over global defaults for imported values.
- Match indicators using code, canonical name and configured aliases.
- Parse both line-oriented table extraction and OCR-like text.
- Extract supported vital values: blood pressure, pulse, SpO2, temperature and weight.
- Never silently save parsed medical values; import requires explicit patient confirmation.

## UI
The UI remains restrained and application-like rather than an AI-card wall.
- Dashboard: current measurements, alert summary, recent changes, recent lab studies and imported documents.
- Documents: upload, processing status, detected-result count, review/import action, original file and technical extraction view.
- Review: editable structured lab rows, selectable rows, extracted vitals, import confirmation.
- Analyses: manual entry remains available, but history is central and statuses are localized.
- Analytics: vital trends plus selectable laboratory indicator history.
- Alerts: unread/all filters, range/trend context, mark read.
- Admin indicator directory: aliases and optional marked-deviation thresholds.

## Safety and data integrity
- Patient ownership is checked on all resources.
- Imported data is linked to its source document analysis.
- A document analysis can only be imported once unless explicitly reprocessed before import.
- Original file and extracted text remain available for verification.
- Copy throughout the UI states that reference ranges can vary and that the application does not diagnose.

## Deployment
Use the user's non-conflicting local ports by default:
- Frontend: `http://localhost:8081`
- Backend/Swagger: `http://localhost:8001` / `http://localhost:8001/docs`
Internal Docker ports remain 80 and 8000.
