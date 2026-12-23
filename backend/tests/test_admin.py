def auth(tokens): return {'Authorization':f"Bearer {tokens['access_token']}"}

def test_patient_cannot_open_admin_users(client, patient_tokens):
    assert client.get('/api/admin/users',headers=auth(patient_tokens)).status_code==403

def test_seeded_admin_can_list_users(client):
    from app.seed import seed_database
    seed_database()
    r=client.post('/api/auth/login',json={'email':'admin@medscope.example.com','password':'Admin123!'})
    assert r.status_code==200
    r=client.get('/api/admin/users',headers={'Authorization':f"Bearer {r.json()['access_token']}"})
    assert r.status_code==200
    assert any(x['role']=='ADMIN' for x in r.json())
