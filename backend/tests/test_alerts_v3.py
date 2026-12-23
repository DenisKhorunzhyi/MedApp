
def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_alert_control_summary_and_source_details(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    indicators = client.get('/api/labs/indicators', headers=auth(patient_tokens)).json()
    hgb = next(x for x in indicators if x['code'] == 'HGB')
    r = client.post('/api/labs/tests', headers=auth(patient_tokens), json={
        'title': 'Контрольний аналіз', 'lab_name': 'Demo Lab', 'collected_at': '2026-09-16T08:00:00',
        'results': [{'indicator_id': hgb['id'], 'value': 110, 'unit_override': 'г/л', 'ref_min_override': 130, 'ref_max_override': 170}]
    })
    assert r.status_code == 201, r.text
    summary = client.get('/api/alerts/summary', headers=auth(patient_tokens))
    assert summary.status_code == 200, summary.text
    payload = summary.json()
    assert payload['deviations'] >= 1
    assert 'trends' in payload and 'needs_review' in payload
    alerts = client.get('/api/alerts', headers=auth(patient_tokens)).json()
    source = next(x for x in alerts if x['source_id'] == r.json()['id'] and x['kind'] == 'lab_range')
    assert source['source']['test_title'] == 'Контрольний аналіз'
    assert source['source']['value'] == 110
    assert source['source']['ref_min'] == 130
    assert source['source']['ref_max'] == 170
