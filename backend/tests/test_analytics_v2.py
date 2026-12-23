
def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_summary_contains_alert_counts_recent_changes_and_lab_series(client, patient_tokens):
    from app.seed import seed_database
    seed_database()
    r=client.get('/api/analytics/summary',headers=auth(patient_tokens))
    assert r.status_code==200, r.text
    data=r.json()
    assert 'alerts' in data
    assert {'unread','total'} <= set(data['alerts'])
    assert 'recent_changes' in data
    assert 'lab_series' in data
    assert isinstance(data['lab_series'], list)
    if data['lab_series']:
        first=data['lab_series'][0]
        assert {'indicator_id','name','unit','points'} <= set(first)
