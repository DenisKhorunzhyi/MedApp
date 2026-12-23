def auth(tokens): return {'Authorization':f"Bearer {tokens['access_token']}"}

def test_patient_can_create_and_list_vitals(client, patient_tokens):
    payload={'measured_at':'2026-09-16T10:30:00','weight_kg':72.4,'systolic':122,'diastolic':78,'pulse':68,'spo2':98,'temperature':36.6}
    r=client.post('/api/vitals',json=payload,headers=auth(patient_tokens))
    assert r.status_code==201, r.text
    r=client.get('/api/vitals',headers=auth(patient_tokens))
    assert r.status_code==200
    assert len(r.json())>=1
    assert r.json()[0]['systolic']==122
