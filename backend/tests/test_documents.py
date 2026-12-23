from io import BytesIO

def auth(tokens): return {'Authorization':f"Bearer {tokens['access_token']}"}

def test_txt_document_upload_and_extract(client, patient_tokens):
    r=client.post('/api/documents',headers=auth(patient_tokens),files={'file':('result.txt',BytesIO('Hemoglobin 145 g/L'.encode()),'text/plain')},data={'category':'lab_report'})
    assert r.status_code==201, r.text
    doc=r.json()
    assert doc['original_name']=='result.txt'
    r=client.get(f"/api/documents/{doc['id']}/extraction",headers=auth(patient_tokens))
    assert r.status_code==200
    assert 'Hemoglobin' in r.json()['text']
