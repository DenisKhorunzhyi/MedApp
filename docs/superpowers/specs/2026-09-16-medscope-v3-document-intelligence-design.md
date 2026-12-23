# MedScope v3: Document Intelligence & Health Dynamics — Design

## Goal
Transform MedScope from a narrow laboratory-document importer into a broader personal medical analyzer that can recognize many common laboratory report layouts, preserve non-laboratory medical documents, detect deviations and directional trends, and generate presentation-ready PDF/XLSX reports from populated demo data.

## Product flow
1. Patient uploads PDF, scanned PDF, image, DOCX, or TXT.
2. File text is extracted; scanned PDFs fall back to OCR.
3. The document is classified (CBC, biochemistry, hormones, urinalysis, coagulation, vitamins/minerals, inflammation, other lab report, ultrasound/ECG/imaging conclusion/doctor conclusion/discharge/other).
4. Lab-like documents are parsed generically into rows: analyte name, value, unit, reference interval and status.
5. Parsed rows are matched against the indicator catalog by aliases and unit. Unknown analytes remain reviewable and can be added to the catalog during import.
6. Patient reviews the extracted data and explicitly imports it into the medical history.
7. Imported values drive deviations, trend detection, analytics and reports.

## Date rules
Do not use the patient's birth date as the study date. Prefer labels in this order: sample/collection date, study date, order date, report/print date. Birth-date labels are explicitly excluded.

## Indicator model
The catalog contains separate codes for percentage and absolute forms of the same analyte where relevant (e.g. LYM_PCT and LYM_ABS). Imported report reference intervals override catalog defaults. The seed catalog covers CBC indices, biochemistry, kidney/liver markers, lipids, glucose metabolism, thyroid/hormones, coagulation, urinalysis, vitamins/minerals and inflammatory markers.

## Non-laboratory documents
Non-lab documents are still classified and stored. MedScope exposes extracted text and document type but does not infer diagnoses or treatment. They appear in medical history/reports as documents rather than lab results.

## Alerts / Control page
Rename the user-facing concept from “unread notifications” to “Indicator control”. Show three counts: outside reference, trends, needs review. Tabs: All / Deviations / Trends. Empty state explains what the page does and links to analyses/documents. Alerts include source test, value, reference interval and navigation to the source test.

## Reports
Primary exports:
1. General health summary PDF.
2. Laboratory dynamics PDF.
3. Vital-sign dynamics PDF.
4. Deviations and trends PDF.
5. Medical history PDF.
6. Full analytical XLSX workbook with sheets Overview, Vitals, Laboratory, Deviations, Dynamics, Documents.
CSV remains only as a technical raw export and uses semicolon delimiter for spreadsheet compatibility.

## Demo content
Seed the demo patient with at least six dated laboratory tests and multiple vital measurements to show real trend charts and alerts. Demo data must be clearly identified as synthetic.

## Safety
MedScope describes factual relationships to stored reference intervals and direction of change. It must not diagnose disease or prescribe treatment.
