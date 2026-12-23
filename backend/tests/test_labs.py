def auth(tokens): return {'Authorization':f"Bearer {tokens['access_token']}"}

def test_patient_can_create_lab_test_and_status_is_computed(client, patient_tokens):
    # seed endpoint is available in test mode through admin bootstrap helper
    from app.seed import seed_database
    seed_database()
    indicators=client.get('/api/labs/indicators',headers=auth(patient_tokens)).json()
    hb=next(x for x in indicators if x['code']=='HGB')
    r=client.post('/api/labs/tests',headers=auth(patient_tokens),json={
        'title':'Загальний аналіз крові','lab_name':'Demo Lab','collected_at':'2026-09-15T08:00:00',
        'results':[{'indicator_id':hb['id'],'value':110}]
    })
    assert r.status_code==201, r.text
    data=r.json()
    assert data['results'][0]['status']=='low'
