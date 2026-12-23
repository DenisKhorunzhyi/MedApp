from io import BytesIO


def auth(tokens):
    return {'Authorization': f"Bearer {tokens['access_token']}"}


def test_non_lab_medical_document_is_classified_and_reviewable(client, patient_tokens):
    text = 'УЗД органів черевної порожнини\nВисновок: тестовий опис без лабораторних показників.'
    r = client.post('/api/documents', headers=auth(patient_tokens), files={'file': ('ultrasound.txt', BytesIO(text.encode('utf-8')), 'text/plain')}, data={'category': 'other'})
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc['document_type'] == 'ultrasound'
    assert doc['document_type_label'] == 'Ультразвукове дослідження'
    assert doc['analysis_status'] == 'ready'
    review = client.get(f"/api/documents/{doc['id']}/analysis", headers=auth(patient_tokens))
    assert review.status_code == 200
    assert review.json()['document_type'] == 'ultrasound'
    assert review.json()['detected_count'] == 0
