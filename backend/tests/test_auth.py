def test_register_login_and_me(client):
    r=client.post('/api/auth/register',json={'email':'alice@example.com','password':'StrongPass123!','first_name':'Alice','last_name':'Stone'})
    assert r.status_code==201
    r=client.post('/api/auth/login',json={'email':'alice@example.com','password':'StrongPass123!'})
    assert r.status_code==200
    token=r.json()['access_token']
    r=client.get('/api/auth/me',headers={'Authorization':f'Bearer {token}'})
    assert r.status_code==200
    assert r.json()['email']=='alice@example.com'
    assert r.json()['role']=='PATIENT'

def test_me_requires_token(client):
    assert client.get('/api/auth/me').status_code==401
