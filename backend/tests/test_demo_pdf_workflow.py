from pathlib import Path


def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_demo_pdf_is_structured_for_review(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    pdf = Path(__file__).resolve().parents[2] / 'demo' / 'Test_Medical_Lab_Report_Ivanenko.pdf'
    with pdf.open('rb') as f:
        r = client.post(
            '/api/documents',
            headers=auth(patient_tokens),
            files={'file': ('Test_Medical_Lab_Report_Ivanenko.pdf', f, 'application/pdf')},
            data={'category': 'lab_report'},
        )
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc['analysis_status'] == 'ready'
    assert doc['detected_count'] >= 15
    assert doc['warnings_count'] >= 4
    analysis = client.get(f"/api/documents/{doc['id']}/analysis", headers=auth(patient_tokens)).json()
    assert analysis['vital_candidates']['systolic'] == 138
    assert analysis['vital_candidates']['diastolic'] == 88
    assert analysis['vital_candidates']['spo2'] == 97
