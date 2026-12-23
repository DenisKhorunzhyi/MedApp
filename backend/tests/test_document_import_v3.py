from io import BytesIO


def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_unknown_analyte_can_be_confirmed_and_imported(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    text = '''Дата дослідження: 16.09.2026\nНовий тестовий маркер\n7.4\nмг/л\n2.0 - 6.0\n'''
    r = client.post('/api/documents', headers=auth(patient_tokens), files={'file': ('unknown.txt', BytesIO(text.encode('utf-8')), 'text/plain')}, data={'category': 'lab_report'})
    assert r.status_code == 201, r.text
    doc = r.json()
    review = client.get(f"/api/documents/{doc['id']}/analysis", headers=auth(patient_tokens)).json()
    assert review['unknown_candidates']
    candidate = review['unknown_candidates'][0]
    payload = {
        'report_title': 'Тест невідомого маркера',
        'lab_name': 'Demo Lab',
        'collected_at': '2026-09-16T00:00:00',
        'lab_results': [{
            'indicator_id': None,
            'raw_name': candidate['name'],
            'raw_code': 'AUTO_DEMO_MARKER',
            'category': 'Автоматично розпізнані',
            'value': candidate['value'],
            'unit_override': candidate['unit'],
            'ref_min_override': candidate['ref_min'],
            'ref_max_override': candidate['ref_max'],
        }]
    }
    imported = client.post(f"/api/documents/{doc['id']}/import", headers=auth(patient_tokens), json=payload)
    assert imported.status_code == 201, imported.text
    test_id = imported.json()['lab_test_id']
    lab = client.get(f'/api/labs/tests/{test_id}', headers=auth(patient_tokens)).json()
    assert any(x['name'] == 'Новий тестовий маркер' and x['status'] == 'high' for x in lab['results'])
    indicators = client.get('/api/labs/indicators', headers=auth(patient_tokens)).json()
    assert any(x['code'] == 'AUTO_DEMO_MARKER' for x in indicators)
