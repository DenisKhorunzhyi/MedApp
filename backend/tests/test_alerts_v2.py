
def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_three_consecutive_lab_values_create_directional_trend_alert(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    indicators=client.get('/api/labs/indicators',headers=auth(patient_tokens)).json()
    hb=next(x for x in indicators if x['code']=='HGB')
    for date,value in [('2026-06-01T08:00:00',145),('2026-07-01T08:00:00',137),('2026-08-01T08:00:00',128)]:
        r=client.post('/api/labs/tests',headers=auth(patient_tokens),json={
            'title':'CBC','lab_name':'Trend Lab','collected_at':date,
            'results':[{'indicator_id':hb['id'],'value':value}]
        })
        assert r.status_code==201, r.text
    alerts=client.get('/api/alerts',headers=auth(patient_tokens)).json()
    trend=[a for a in alerts if a['kind']=='lab_trend' and a.get('indicator_id')==hb['id']]
    assert trend
    assert 'зниж' in trend[0]['message'].lower()


def test_alert_can_be_marked_read(client, patient_tokens):
    alerts=client.get('/api/alerts',headers=auth(patient_tokens)).json()
    assert alerts
    alert=alerts[0]
    r=client.patch(f"/api/alerts/{alert['id']}/read",headers=auth(patient_tokens))
    assert r.status_code==200
    assert r.json()['read_at'] is not None


def test_marked_severity_requires_explicit_threshold(client, patient_tokens):
    from sqlalchemy import select
    from app.db.session import SessionLocal
    from app.models import LabIndicatorDefinition
    from app.seed import seed_database
    seed_database()
    db=SessionLocal()
    try:
        hb=db.scalar(select(LabIndicatorDefinition).where(LabIndicatorDefinition.code=='HGB'))
        hb.marked_low=100
        db.commit()
        indicator_id=hb.id
    finally:
        db.close()
    r=client.post('/api/labs/tests',headers=auth(patient_tokens),json={
        'title':'Marked threshold test','lab_name':'Test','collected_at':'2026-09-02T08:00:00',
        'results':[{'indicator_id':indicator_id,'value':90}]
    })
    assert r.status_code==201, r.text
    alerts=client.get('/api/alerts',headers=auth(patient_tokens)).json()
    row=next(a for a in alerts if a['source_id']==r.json()['id'] and a['kind']=='lab_range')
    assert row['severity']=='marked'
