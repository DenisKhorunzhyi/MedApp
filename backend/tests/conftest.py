import os
from pathlib import Path

os.environ['DATABASE_URL'] = 'sqlite+pysqlite:///./test_medical.db'
os.environ['STORAGE_DIR'] = './test_storage'
os.environ['JWT_SECRET'] = 'test-secret-change-me-32-bytes-minimum-key'

import pytest
from fastapi.testclient import TestClient

@pytest.fixture(scope='session')
def client():
    from app.db.base import Base
    from app.db.session import engine
    from app.main import app
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    p = Path('test_medical.db')
    if p.exists(): p.unlink()
    import shutil
    shutil.rmtree('test_storage', ignore_errors=True)

@pytest.fixture
def patient_tokens(client):
    email='patient@example.com'; password='Patient123!'
    r=client.post('/api/auth/register', json={'email':email,'password':password,'first_name':'Test','last_name':'Patient'})
    if r.status_code not in (201,409):
        raise AssertionError(r.text)
    r=client.post('/api/auth/login', json={'email':email,'password':password})
    assert r.status_code==200, r.text
    return r.json()
