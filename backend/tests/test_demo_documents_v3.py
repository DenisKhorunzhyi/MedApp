from pathlib import Path
from types import SimpleNamespace


def _catalog():
    from app.seed import DEFAULT_INDICATORS
    return [
        SimpleNamespace(id=i + 1, code=c, name=n, category=cat, unit=u, ref_min=lo, ref_max=hi, aliases=a)
        for i, (c, n, cat, u, lo, hi, a) in enumerate(DEFAULT_INDICATORS)
    ]


def test_packaged_demo_documents_extract_and_classify():
    from app.services.files import extract_text
    from app.services.document_parser import parse_medical_document

    root = Path(__file__).resolve().parents[2] / 'demo' / 'documents'
    expected = {
        '01_cbc_demo.pdf': ('cbc', 8),
        '02_biochemistry_demo.pdf': ('biochemistry', 7),
        '03_thyroid_demo.pdf': ('thyroid', 4),
        '04_coagulation_demo.pdf': ('coagulation', 5),
        '05_urinalysis_demo.pdf': ('urinalysis', 6),
        '06_ultrasound_demo.pdf': ('ultrasound', 0),
    }
    for filename, (document_type, min_count) in expected.items():
        text, status, error = extract_text(root / filename)
        assert status == 'done', (filename, error)
        parsed = parse_medical_document(text, _catalog())
        assert parsed['document_type'] == document_type, filename
        assert parsed['detected_count'] >= min_count, filename
