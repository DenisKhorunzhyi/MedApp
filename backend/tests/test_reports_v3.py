from io import BytesIO
from openpyxl import load_workbook


def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_reporting_suite_returns_five_pdfs_and_analytical_xlsx(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    pdf_endpoints = [
        '/api/reports/health-summary.pdf',
        '/api/reports/lab-dynamics.pdf',
        '/api/reports/vitals-dynamics.pdf',
        '/api/reports/alerts.pdf',
        '/api/reports/medical-history.pdf',
    ]
    for endpoint in pdf_endpoints:
        r = client.get(endpoint, headers=auth(patient_tokens))
        assert r.status_code == 200, (endpoint, r.text)
        assert r.headers['content-type'].startswith('application/pdf')
        assert r.content.startswith(b'%PDF')
        assert len(r.content) > 1000

    xlsx = client.get('/api/reports/health-data.xlsx', headers=auth(patient_tokens))
    assert xlsx.status_code == 200, xlsx.text
    wb = load_workbook(BytesIO(xlsx.content), read_only=True)
    assert {'Огляд','Життєві показники','Лабораторні результати','Відхилення','Динаміка','Документи'} <= set(wb.sheetnames)


def test_raw_csv_uses_semicolon_for_excel_compatibility(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    r = client.get('/api/reports/health-data.csv', headers=auth(patient_tokens))
    assert r.status_code == 200
    first = r.content.decode('utf-8-sig').splitlines()[0]
    assert first == 'type;date;name;value;unit;status'
