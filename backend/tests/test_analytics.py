def auth(tokens): return {'Authorization':f"Bearer {tokens['access_token']}"}

def test_analytics_summary_contains_trends(client, patient_tokens):
    client.post('/api/vitals',headers=auth(patient_tokens),json={'measured_at':'2026-09-16T09:00:00','weight_kg':71.0,'systolic':118,'diastolic':76,'pulse':66,'spo2':99,'temperature':36.5})
    r=client.get('/api/analytics/summary',headers=auth(patient_tokens))
    assert r.status_code==200
    data=r.json()
    assert data['latest_vital']['weight_kg'] is not None
    assert len(data['trends']['weight'])>=1
