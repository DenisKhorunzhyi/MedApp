from io import BytesIO


def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_lab_report_upload_can_be_reviewed_and_imported(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    text='''Дата дослідження\n16.09.2026\nГемоглобін\n128\nг/л\n130-170\nХолестерин загальний\n5.8\nммоль/л\n3.0-5.2\nПульс\n84\nуд/хв\nSpO₂\n97\n%\n'''
    r=client.post('/api/documents',headers=auth(patient_tokens),files={'file':('lab.txt',BytesIO(text.encode()),'text/plain')},data={'category':'lab_report'})
    assert r.status_code==201, r.text
    doc=r.json()
    assert doc['analysis_status']=='ready'
    assert doc['detected_count']>=2
    assert doc['warnings_count']>=2

    review=client.get(f"/api/documents/{doc['id']}/analysis",headers=auth(patient_tokens))
    assert review.status_code==200, review.text
    payload=review.json()
    assert payload['status']=='ready'
    assert any(x['code']=='HGB' for x in payload['lab_candidates'])

    import_payload={
        'report_title':'Імпортований лабораторний звіт',
        'lab_name':'Test Lab',
        'collected_at':'2026-09-16T00:00:00',
        'lab_results':[
            {
                'indicator_id':x['indicator_id'],
                'value':x['value'],
                'unit_override':x['unit'],
                'ref_min_override':x['ref_min'],
                'ref_max_override':x['ref_max']
            }
            for x in payload['lab_candidates']
        ],
        'vital': {'measured_at':'2026-09-16T00:00:00','pulse':84,'spo2':97}
    }
    r=client.post(f"/api/documents/{doc['id']}/import",headers=auth(patient_tokens),json=import_payload)
    assert r.status_code==201, r.text
    imported=r.json()
    assert imported['status']=='imported'
    assert imported['lab_test_id'] is not None
    assert imported['vital_id'] is not None

    alerts=client.get('/api/alerts',headers=auth(patient_tokens))
    assert alerts.status_code==200
    assert any(a['kind']=='lab_range' for a in alerts.json())
