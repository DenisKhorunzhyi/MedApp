from types import SimpleNamespace


def indicators():
    return [
        SimpleNamespace(id=1, code='HGB', name='Гемоглобін', aliases=['hemoglobin','гемоглобин'], unit='г/л', ref_min=130, ref_max=170),
        SimpleNamespace(id=2, code='HCT', name='Гематокрит', aliases=['hematocrit'], unit='%', ref_min=40, ref_max=50),
        SimpleNamespace(id=3, code='CHOL', name='Холестерин загальний', aliases=['загальний холестерин','холестерин общий','cholesterol'], unit='ммоль/л', ref_min=3.0, ref_max=5.2),
    ]


def test_parser_extracts_labs_report_ranges_date_and_vitals():
    from app.services.document_parser import parse_medical_document
    text='''
Дата дослідження
16.09.2026
Гемоглобін
128
г/л
130-170
Нижче
Гематокрит
39.5
%
40-50
Нижче
Холестерин загальний
5.8
ммоль/л
3.0-5.2
Вище
Артеріальний тиск
138/88
мм рт. ст.
Пульс
84
уд/хв
SpO₂
97
%
Температура
36.7
°C
Вага
82.4
кг
'''
    result=parse_medical_document(text, indicators())
    assert result['collected_at'].startswith('2026-09-16')
    assert len(result['lab_candidates'])==3
    hgb=next(x for x in result['lab_candidates'] if x['code']=='HGB')
    assert hgb['value']==128
    assert hgb['ref_min']==130
    assert hgb['ref_max']==170
    assert hgb['status']=='low'
    assert result['vital_candidates']['systolic']==138
    assert result['vital_candidates']['diastolic']==88
    assert result['vital_candidates']['pulse']==84
    assert result['vital_candidates']['spo2']==97
    assert result['vital_candidates']['temperature']==36.7
    assert result['vital_candidates']['weight_kg']==82.4


def test_parser_handles_inline_table_rows_from_docx_or_ocr():
    from app.services.document_parser import parse_medical_document
    text='''Collection date 16.09.2026\nHemoglobin\t128\tg/L\t130-170\nHematocrit 39.5 % 40-50\nCholesterol 5.8 mmol/L 3.0-5.2\n'''
    result=parse_medical_document(text, indicators())
    assert len(result['lab_candidates'])==3
    assert next(x for x in result['lab_candidates'] if x['code']=='HGB')['value']==128
    assert next(x for x in result['lab_candidates'] if x['code']=='HCT')['ref_min']==40
    assert next(x for x in result['lab_candidates'] if x['code']=='CHOL')['ref_max']==5.2
