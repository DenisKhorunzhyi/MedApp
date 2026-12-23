# MedScope v3 REST API

Swagger: `http://localhost:8001/docs`.

## Route groups

- `/api/auth` — реєстрація, login, refresh, поточний користувач;
- `/api/profile` — профіль пацієнта;
- `/api/vitals` — життєві показники;
- `/api/labs` — довідник, дослідження, історія показника;
- `/api/documents` — upload/list/download/delete, extraction, універсальний аналіз, re-analysis, підтверджений import;
- `/api/alerts` — контроль відхилень/тенденцій, summary, mark reviewed;
- `/api/analytics/summary` — лабораторні та життєві часові ряди;
- `/api/reports` — PDF/XLSX/CSV;
- `/api/admin` — користувачі, довідник, правила, audit log.

## Document workflow

- `POST /api/documents` — зберігає файл, вилучає текст/OCR і класифікує медичний документ;
- `GET /api/documents/{id}/analysis` — повертає відомі й нові числові кандидати, життєві показники, дату та тип документа;
- `POST /api/documents/{id}/reanalyze` — повторний аналіз до імпорту;
- `POST /api/documents/{id}/import` — явне підтвердження користувача; створює лабораторне дослідження/вимірювання та контрольні повідомлення;
- `GET /api/documents/{id}/extraction` — вилучений текст;
- `GET /api/documents/{id}/download` — оригінальний файл.

## Reports

- `/api/reports/health-summary.pdf`
- `/api/reports/lab-dynamics.pdf`
- `/api/reports/vitals-dynamics.pdf`
- `/api/reports/alerts.pdf`
- `/api/reports/medical-history.pdf`
- `/api/reports/health-data.xlsx`
- `/api/reports/health-data.csv` — технічний `;`-CSV.
