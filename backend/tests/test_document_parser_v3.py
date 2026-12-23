from types import SimpleNamespace


def catalog():
    return [
        SimpleNamespace(id=1, code='WBC', name='Лейкоцити', aliases=['лейкоцити','лейкоциты','wbc'], unit='Г/л', ref_min=3.9, ref_max=10.2),
        SimpleNamespace(id=2, code='RBC', name='Еритроцити', aliases=['еритроцити','эритроциты','rbc'], unit='Т/л', ref_min=4.3, ref_max=5.75),
        SimpleNamespace(id=3, code='HGB', name='Гемоглобін', aliases=['гемоглобін','гемоглобин','hemoglobin'], unit='г/л', ref_min=135, ref_max=172),
        SimpleNamespace(id=4, code='LYM_PCT', name='Лімфоцити', aliases=['лімфоцити','лимфоциты'], unit='%', ref_min=20, ref_max=44),
        SimpleNamespace(id=5, code='LYM_ABS', name='Лімфоцити', aliases=['лімфоцити','лимфоциты'], unit='Г/л', ref_min=1.1, ref_max=4.5),
        SimpleNamespace(id=6, code='ESR', name='Швидкість осідання еритроцитів', aliases=['швидкість осідання еритроцитів','шое','сое','esr'], unit='мм/год', ref_min=0, ref_max=10),
    ]


def test_v3_parser_uses_order_date_not_birth_date_and_keeps_duplicate_units():
    from app.services.document_parser import parse_medical_document
    text = '''
Назва дослідження\nРезультат\nОдиниці вимірювання\nРеферентні значення
Загальний розгорнутий аналіз крові
Лейкоцити\n15.50*\nГ/л\n3,9 - 10,2
Еритроцити\n5.36\nТ/л\n4,3 - 5,75
Гемоглобін\n158\nг/л\n135 - 172
Лімфоцити\n19.12*\n%\n20 - 44
Лімфоцити\n2.96\nГ/л\n1,1 - 4,5
Пацієнт:\nТестовий Пацієнт
Дата народж.\n23.09.2002
Дата замовлення:\n14.08.2023 12:33
Швидкість осідання еритроцитів\n5\n< 10
'''
    result = parse_medical_document(text, catalog())
    assert result['collected_at'].startswith('2023-08-14')
    assert result['document_type'] == 'cbc'
    assert result['detected_count'] >= 6
    pct = next(x for x in result['lab_candidates'] if x['code'] == 'LYM_PCT')
    absolute = next(x for x in result['lab_candidates'] if x['code'] == 'LYM_ABS')
    assert pct['value'] == 19.12 and pct['unit'] == '%'
    assert absolute['value'] == 2.96 and 'л' in absolute['unit'].lower()
    esr = next(x for x in result['lab_candidates'] if x['code'] == 'ESR')
    assert esr['value'] == 5
    assert esr['ref_max'] == 10


def test_v3_parser_returns_unknown_structured_analytes_instead_of_dropping_them():
    from app.services.document_parser import parse_medical_document
    text = '''Дата дослідження: 16.09.2026
Тромбокрит\n0.199\n%\n0.14 - 0.28
Середній об`єм еритроцитів\n86.2\nfL\n80 - 99
'''
    result = parse_medical_document(text, catalog())
    names = {x['name'] for x in result['unknown_candidates']}
    assert 'Тромбокрит' in names
    assert any('об`єм еритроцитів' in name for name in names)
    assert all(x['value'] is not None for x in result['unknown_candidates'])


def test_v3_parser_classifies_common_non_lab_documents():
    from app.services.document_parser import parse_medical_document
    ultrasound = parse_medical_document('''УЗД органів черевної порожнини\nВисновок: ехографічні зміни не виявлені.''', catalog())
    assert ultrasound['document_type'] == 'ultrasound'
    assert ultrasound['detected_count'] == 0

    ecg = parse_medical_document('''ЕЛЕКТРОКАРДІОГРАМА\nЕКГ\nВисновок: синусовий ритм.''', catalog())
    assert ecg['document_type'] == 'ecg'

def test_extended_catalog_recognizes_full_cbc_style_report():
    from app.seed import DEFAULT_INDICATORS
    from app.services.document_parser import parse_medical_document
    defs = [SimpleNamespace(id=i+1, code=c, name=n, category=cat, unit=u, ref_min=lo, ref_max=hi, aliases=a) for i,(c,n,cat,u,lo,hi,a) in enumerate(DEFAULT_INDICATORS)]
    text = '''Загальний розгорнутий аналіз крові
Лейкоцити\n15.50*\nГ/л\n3,9 - 10,2
Еритроцити\n5.36\nТ/л\n4,3 - 5,75
Гемоглобін\n158\nг/л\n135 - 172
Гематокрит\n46.2\n%\n39,5 - 50,5
Тромбоцити\n221\nГ/л\n166 - 389
Тромбокрит\n0.199\n%\n0.14 - 0.28
Незрілі гранулоцити\n0.05\nГ/л\n0.0 - 0.08
Незрілі гранулоцити\n0.3\n%\n0.0 - 1.1
Середній об`єм еритроцитів\n86.2\nfL\n80 - 99
Середній вміст гемоглобіну в одному\nеритроциті\n29.4\nпг\n27 - 33,5
Середня концентрація гемоглобіну в\nеритроцитах\n341\nГ/л\n315 - 360
Ширина розподілення еритроцитів по\nоб`єму\n13.5\n%\n11,5 - 14,7
Середній об`єм тромбоцитів\n9.0\nfL\n5.9 - 9.90
Ширина розподілення тромбоцитів\nпо об`єму\n16.9\n%\n15,7 - 18
Загальні нейтрофіли (сегментоядерні\nта паличкоядерні)\n73.37*\n%\n40 - 70
Загальні нейтрофіли (сегментоядерні\nта паличкоядерні)\n11.37*\nГ/л\n1,7 - 7,2
Лімфоцити\n19.12*\n%\n20 - 44
Лімфоцити\n2.96\nГ/л\n1,1 - 4,5
Моноцити\n7.11\n%\n2 - 9,5
Моноцити\n1.10*\nГ/л\n0,1 - 0,9
Еозинофіли\n0.20*\n%\n0,5 - 5,5
Еозинофіли\n0.03\nГ/л\n0.02 - 0.5
Базофіли\n0.20\n%\n0 - 1.75
Базофіли\n0.03\nГ/л\n0 - 0.2
Метамієлоцити\n0\n%\n0 - 0
Метамієлоцити\n0.000000\nГ/л\n0 - 0
Мієлоцити\n0\n%\n0 - 0
Мієлоцити\n0.000000\nГ/л\n0 - 0
Віроцити\n0\n%\n0 - 0
Віроцити\n0.000000\nГ/л\n0 - 0
Швидкість осідання еритроцитів\n5\n< 10
Дата замовлення:\n14.08.2023 12:33
'''
    result = parse_medical_document(text, defs)
    assert result['detected_count'] >= 30
    assert len(result['unknown_candidates']) <= 1
    assert any(x['code'] == 'PCT' for x in result['lab_candidates'])
    assert any(x['code'] == 'MCV' for x in result['lab_candidates'])
    assert any(x['code'] == 'BASO_ABS' for x in result['lab_candidates'])


def test_parser_supports_biochemistry_thyroid_coagulation_and_urinalysis_units():
    from app.seed import DEFAULT_INDICATORS
    from app.services.document_parser import parse_medical_document
    defs = [SimpleNamespace(id=i+1, code=c, name=n, category=cat, unit=u, ref_min=lo, ref_max=hi, aliases=a) for i,(c,n,cat,u,lo,hi,a) in enumerate(DEFAULT_INDICATORS)]

    biochem = parse_medical_document('''Біохімічне дослідження\nДата дослідження: 11.09.2026\nАЛТ\n28\nОд/л\n0 - 41\nКреатинін\n91\nмкмоль/л\n62 - 106\nФеритин\n36\nнг/мл\n20 - 250\n''', defs)
    assert biochem['document_type'] == 'biochemistry'
    assert {x['code'] for x in biochem['lab_candidates']} >= {'ALT','CREA','FERR'}

    thyroid = parse_medical_document('''Тиреоїдний профіль\nДата забору: 10.09.2026\nТТГ\n2.15\nмМО/л\n0.4 - 4.0\nТ4 вільний\n15.2\nпмоль/л\n12 - 22\nАнтитіла до ТПО\n18\nМО/мл\n< 35\n''', defs)
    assert thyroid['document_type'] == 'thyroid'
    assert {x['code'] for x in thyroid['lab_candidates']} >= {'TSH','FT4','AT_TPO'}

    coag = parse_medical_document('''Коагулограма\nДата дослідження: 09.09.2026\nМНВ\n1.03\nratio\n0.8 - 1.2\nПротромбіновий час\n12.4\nс\n10 - 14\nАЧТЧ\n31\nс\n24 - 35\nФібриноген\n3.1\nг/л\n2 - 4\n''', defs)
    assert coag['document_type'] == 'coagulation'
    assert {x['code'] for x in coag['lab_candidates']} >= {'INR','PT','APTT','FIBR'}

    urine = parse_medical_document('''Загальний аналіз сечі\nДата дослідження: 08.09.2026\npH сечі\n6.0\npH\n5 - 7.5\nПитома вага сечі\n1.018\nвідн. од.\n1.005 - 1.030\nЛейкоцити у сечі\n3\nв п/з\n0 - 5\n''', defs)
    assert urine['document_type'] == 'urinalysis'
    assert {x['code'] for x in urine['lab_candidates']} >= {'UR_PH','UR_SG','UR_WBC'}


def test_biochemistry_title_is_not_misclassified_as_lipid_profile_when_it_contains_cholesterol():
    from app.seed import DEFAULT_INDICATORS
    from app.services.document_parser import parse_medical_document
    defs = [SimpleNamespace(id=i+1, code=c, name=n, category=cat, unit=u, ref_min=lo, ref_max=hi, aliases=a) for i,(c,n,cat,u,lo,hi,a) in enumerate(DEFAULT_INDICATORS)]
    result = parse_medical_document('''Біохімічне дослідження крові\nДата дослідження: 05.09.2026\nАЛТ\n31\nОд/л\n0 - 41\nХолестерин загальний\n5.8\nммоль/л\n3.0 - 5.2\n''', defs)
    assert result['document_type'] == 'biochemistry'
