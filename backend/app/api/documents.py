from datetime import datetime
import hashlib
import re
from pathlib import Path
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import (
    User, Document, DocumentExtraction, DocumentAnalysis,
    LabIndicatorDefinition, LabTest, LabResult, VitalMeasurement,
)
from app.schemas import DocumentImportIn
from app.api.deps import current_user
from app.services.files import store_upload, extract_text
from app.services.document_parser import parse_medical_document
from app.services.alerts import create_alerts_for_lab_test
from app.services.audit import audit
from app.core.config import settings

router = APIRouter(prefix='/documents', tags=['Documents'])


def _analysis_payload(a: DocumentAnalysis | None):
    if not a:
        return None
    return {
        'id': a.id,
        'document_id': a.document_id,
        'status': a.status,
        'report_title': a.report_title,
        'document_type': a.document_type,
        'document_type_label': a.document_type_label,
        'lab_name': a.lab_name,
        'collected_at': a.collected_at,
        'lab_candidates': a.lab_candidates or [],
        'unknown_candidates': a.unknown_candidates or [],
        'vital_candidates': a.vital_candidates or {},
        'detected_count': len(a.lab_candidates or []) + len(a.unknown_candidates or []),
        'warnings_count': a.warnings_count or 0,
        'imported_lab_test_id': a.imported_lab_test_id,
        'imported_vital_id': a.imported_vital_id,
        'created_at': a.created_at,
        'updated_at': a.updated_at,
    }


def serialize(d: Document):
    a = d.analysis
    return {
        'id': d.id,
        'original_name': d.original_name,
        'mime_type': d.mime_type,
        'size_bytes': d.size_bytes,
        'sha256': d.sha256,
        'category': d.category,
        'uploaded_at': d.uploaded_at,
        'extraction_status': d.extraction.status if d.extraction else None,
        'analysis_status': a.status if a else 'pending',
        'document_type': a.document_type if a else None,
        'document_type_label': a.document_type_label if a else None,
        'detected_count': (len(a.lab_candidates or []) + len(a.unknown_candidates or [])) if a else 0,
        'warnings_count': a.warnings_count if a else 0,
        'imported_lab_test_id': a.imported_lab_test_id if a else None,
        'imported_vital_id': a.imported_vital_id if a else None,
    }


def _build_analysis(db: Session, d: Document, text: str, extraction_status: str) -> DocumentAnalysis:
    existing = db.scalar(select(DocumentAnalysis).where(DocumentAnalysis.document_id == d.id))
    if existing and existing.status == 'imported':
        raise HTTPException(409, 'Imported analysis cannot be reprocessed')
    if extraction_status != 'done':
        parsed = {'document_type': 'other_medical', 'document_type_label': 'Інший медичний документ', 'lab_candidates': [], 'unknown_candidates': [], 'vital_candidates': {}, 'warnings_count': 0, 'collected_at': None}
        status = 'failed'
    else:
        indicators = db.scalars(select(LabIndicatorDefinition).where(LabIndicatorDefinition.active == True)).all()
        parsed = parse_medical_document(text, indicators)
        has_structured = bool(parsed.get('lab_candidates') or parsed.get('unknown_candidates') or parsed.get('vital_candidates'))
        recognized_document = parsed.get('document_type') not in (None, 'other_medical')
        status = 'ready' if (has_structured or recognized_document) else 'no_results'
    collected = None
    if parsed.get('collected_at'):
        try:
            collected = datetime.fromisoformat(parsed['collected_at'])
        except ValueError:
            collected = None
    if existing:
        existing.status = status
        existing.report_title = Path(d.original_name).stem[:255]
        existing.document_type = parsed.get('document_type')
        existing.document_type_label = parsed.get('document_type_label')
        existing.collected_at = collected
        existing.lab_candidates = parsed.get('lab_candidates', [])
        existing.unknown_candidates = parsed.get('unknown_candidates', [])
        existing.vital_candidates = parsed.get('vital_candidates', {})
        existing.warnings_count = parsed.get('warnings_count', 0)
        return existing
    row = DocumentAnalysis(
        document_id=d.id,
        status=status,
        report_title=Path(d.original_name).stem[:255],
        document_type=parsed.get('document_type'),
        document_type_label=parsed.get('document_type_label'),
        collected_at=collected,
        lab_candidates=parsed.get('lab_candidates', []),
        unknown_candidates=parsed.get('unknown_candidates', []),
        vital_candidates=parsed.get('vital_candidates', {}),
        warnings_count=parsed.get('warnings_count', 0),
    )
    db.add(row)
    return row


@router.post('', status_code=201)
def upload_document(category: str = Form('other'), file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    path, sha, size = store_upload(file, user.id)
    d = Document(
        user_id=user.id,
        original_name=(file.filename or 'document')[:255],
        stored_name=path.name,
        mime_type=file.content_type or 'application/octet-stream',
        size_bytes=size,
        sha256=sha,
        category=category[:60],
    )
    db.add(d)
    db.flush()
    text, status, error = extract_text(path)
    extraction = DocumentExtraction(document_id=d.id, text=text, status=status, error=error)
    db.add(extraction)
    db.flush()
    _build_analysis(db, d, text, status)
    audit(db, user.id, 'upload', 'document', d.id, {'name': d.original_name, 'size': size, 'category': d.category})
    db.commit()
    d = db.scalar(select(Document).where(Document.id == d.id))
    return serialize(d)


@router.get('')
def list_documents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [serialize(d) for d in db.scalars(select(Document).where(Document.user_id == user.id).order_by(Document.uploaded_at.desc())).all()]


@router.get('/{doc_id}/extraction')
def extraction(doc_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user.id))
    if not d or not d.extraction:
        raise HTTPException(404, 'Document not found')
    return {'document_id': d.id, 'status': d.extraction.status, 'text': d.extraction.text, 'error': d.extraction.error}


@router.get('/{doc_id}/analysis')
def analysis(doc_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user.id))
    if not d:
        raise HTTPException(404, 'Document not found')
    if not d.analysis:
        raise HTTPException(404, 'Document has no laboratory analysis')
    return _analysis_payload(d.analysis)


@router.post('/{doc_id}/reanalyze')
def reanalyze(doc_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user.id))
    if not d or not d.extraction:
        raise HTTPException(404, 'Document not found')
    a = _build_analysis(db, d, d.extraction.text, d.extraction.status)
    audit(db, user.id, 'reanalyze', 'document', d.id)
    db.commit()
    db.refresh(a)
    return _analysis_payload(a)


def _indicator_for_import(db: Session, item):
    if item.indicator_id is not None:
        indicator = db.get(LabIndicatorDefinition, item.indicator_id)
        if not indicator or not indicator.active:
            raise HTTPException(400, f'Invalid indicator {item.indicator_id}')
        return indicator
    raw_name = (item.raw_name or '').strip()
    unit = (item.unit_override or '').strip()
    existing = db.scalar(
        select(LabIndicatorDefinition).where(
            LabIndicatorDefinition.name == raw_name,
            LabIndicatorDefinition.unit == unit,
        )
    )
    if existing:
        return existing
    requested = (item.raw_code or '').strip().upper()
    requested = re.sub(r'[^A-Z0-9_]+', '_', requested).strip('_')[:50]
    if not requested:
        digest = hashlib.sha1(f"{raw_name}|{unit}".encode('utf-8')).hexdigest()[:10].upper()
        requested = f'AUTO_{digest}'
    code = requested
    suffix = 2
    while db.scalar(select(LabIndicatorDefinition.id).where(LabIndicatorDefinition.code == code)) is not None:
        code = f'{requested[:45]}_{suffix}'
        suffix += 1
    indicator = LabIndicatorDefinition(
        code=code,
        name=raw_name,
        category=item.category or 'Автоматично розпізнані',
        unit=unit,
        ref_min=item.ref_min_override,
        ref_max=item.ref_max_override,
        aliases=[raw_name],
        active=True,
    )
    db.add(indicator)
    db.flush()
    return indicator


@router.post('/{doc_id}/import', status_code=201)
def import_analysis(doc_id: int, data: DocumentImportIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user.id))
    if not d or not d.analysis:
        raise HTTPException(404, 'Document analysis not found')
    a = d.analysis
    if a.status == 'imported' or a.imported_lab_test_id or a.imported_vital_id:
        raise HTTPException(409, 'Document was already imported')

    lab_test = None
    if data.lab_results:
        lab_test = LabTest(
            user_id=user.id,
            source_document_id=d.id,
            title=data.report_title,
            lab_name=data.lab_name,
            collected_at=data.collected_at,
        )
        db.add(lab_test)
        db.flush()
        for item in data.lab_results:
            indicator = _indicator_for_import(db, item)
            db.add(LabResult(
                lab_test_id=lab_test.id,
                indicator_id=indicator.id,
                value=item.value,
                unit_override=item.unit_override,
                ref_min_override=item.ref_min_override,
                ref_max_override=item.ref_max_override,
                note=item.note,
            ))
        db.flush()
        lab_test = db.scalar(select(LabTest).where(LabTest.id == lab_test.id))
        create_alerts_for_lab_test(db, lab_test)

    vital = None
    if data.vital is not None:
        vital = VitalMeasurement(user_id=user.id, source_document_id=d.id, **data.vital.model_dump())
        db.add(vital)
        db.flush()

    a.status = 'imported'
    a.report_title = data.report_title
    a.lab_name = data.lab_name
    a.collected_at = data.collected_at
    a.imported_lab_test_id = lab_test.id if lab_test else None
    a.imported_vital_id = vital.id if vital else None
    # Keep the user-confirmed values as the final review snapshot.
    confirmed = []
    if lab_test:
        for result in lab_test.results:
            confirmed.append({
                'indicator_id': result.indicator_id,
                'code': result.indicator.code,
                'name': result.indicator.name,
                'value': result.value,
                'unit': result.unit_override or result.indicator.unit,
                'ref_min': result.ref_min_override,
                'ref_max': result.ref_max_override,
            })
    a.lab_candidates = confirmed
    a.unknown_candidates = []
    if data.vital:
        a.vital_candidates = {k: v for k, v in data.vital.model_dump().items() if k != 'measured_at' and v is not None}
    audit(db, user.id, 'import', 'document_analysis', a.id, {'lab_test_id': a.imported_lab_test_id, 'vital_id': a.imported_vital_id})
    db.commit()
    return {
        'status': 'imported',
        'document_id': d.id,
        'lab_test_id': a.imported_lab_test_id,
        'vital_id': a.imported_vital_id,
    }


@router.get('/{doc_id}/download')
def download(doc_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user.id))
    if not d:
        raise HTTPException(404, 'Document not found')
    p = Path(settings.storage_dir) / str(user.id) / d.stored_name
    if not p.exists():
        raise HTTPException(404, 'Stored file missing')
    return FileResponse(p, media_type=d.mime_type, filename=d.original_name)


@router.delete('/{doc_id}', status_code=204)
def delete_document(doc_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    d = db.scalar(select(Document).where(Document.id == doc_id, Document.user_id == user.id))
    if not d:
        raise HTTPException(404, 'Document not found')
    p = Path(settings.storage_dir) / str(user.id) / d.stored_name
    if p.exists():
        p.unlink()
    audit(db, user.id, 'delete', 'document', d.id)
    db.delete(d)
    db.commit()
