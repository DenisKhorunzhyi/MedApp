from collections import defaultdict
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends
from app.db.session import get_db
from app.models import User, VitalMeasurement, LabTest, LabResult, LabIndicatorDefinition, Alert, DocumentAnalysis
from app.api.deps import current_user
from app.api.labs import serialize_test
from app.services.alerts import serialize_alert, range_status

router = APIRouter(prefix='/analytics', tags=['Analytics'])


@router.get('/summary')
def summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    vitals = db.scalars(
        select(VitalMeasurement).where(VitalMeasurement.user_id == user.id).order_by(VitalMeasurement.measured_at.asc())
    ).all()
    tests = db.scalars(
        select(LabTest).where(LabTest.user_id == user.id).order_by(LabTest.collected_at.desc()).limit(50)
    ).all()

    def point(v, key):
        return {'date': v.measured_at.isoformat(), 'value': getattr(v, key)}

    latest = vitals[-1] if vitals else None
    latest_payload = None if not latest else {
        k: getattr(latest, k) for k in ['id', 'measured_at', 'weight_kg', 'systolic', 'diastolic', 'pulse', 'spo2', 'temperature']
    }

    abnormal = []
    for t in tests:
        st = serialize_test(t)
        for r in st['results']:
            if r['status'] != 'normal':
                abnormal.append({'test_id': t.id, 'collected_at': t.collected_at, 'title': t.title, **r})

    rows = db.execute(
        select(LabTest.collected_at, LabTest.id, LabResult, LabIndicatorDefinition)
        .join(LabResult, LabResult.lab_test_id == LabTest.id)
        .join(LabIndicatorDefinition, LabIndicatorDefinition.id == LabResult.indicator_id)
        .where(LabTest.user_id == user.id)
        .order_by(LabTest.collected_at.asc())
    ).all()
    grouped: dict[int, dict] = {}
    for collected_at, test_id, result, indicator in rows:
        low = result.ref_min_override if result.ref_min_override is not None else indicator.ref_min
        high = result.ref_max_override if result.ref_max_override is not None else indicator.ref_max
        series = grouped.setdefault(indicator.id, {
            'indicator_id': indicator.id,
            'code': indicator.code,
            'name': indicator.name,
            'unit': result.unit_override or indicator.unit,
            'points': [],
        })
        series['points'].append({
            'date': collected_at.isoformat(),
            'value': result.value,
            'ref_min': low,
            'ref_max': high,
            'status': range_status(result.value, low, high),
            'test_id': test_id,
        })
    lab_series = sorted(grouped.values(), key=lambda x: x['name'])

    total_alerts = db.scalar(select(func.count()).select_from(Alert).where(Alert.user_id == user.id)) or 0
    unread_alerts = db.scalar(select(func.count()).select_from(Alert).where(Alert.user_id == user.id, Alert.read_at.is_(None))) or 0
    recent_alert_rows = db.scalars(select(Alert).where(Alert.user_id == user.id).order_by(Alert.created_at.desc()).limit(6)).all()

    user_imported_document_ids = {
        x.source_document_id for x in tests if x.source_document_id is not None
    } | {x.source_document_id for x in vitals if x.source_document_id is not None}
    imported_documents = len(user_imported_document_ids)

    recent_changes = []
    if tests:
        latest_test = tests[0]
        latest_serialized = serialize_test(latest_test)
        outside = sum(1 for x in latest_serialized['results'] if x['status'] != 'normal')
        recent_changes.append({
            'kind': 'lab',
            'title': latest_test.title,
            'detail': f'{len(latest_serialized["results"])} показників, {outside} поза референсом',
            'date': latest_test.collected_at,
        })
    for a in recent_alert_rows:
        if a.kind == 'lab_trend':
            recent_changes.append({'kind': 'trend', 'title': a.title, 'detail': a.message, 'date': a.created_at})
    if vitals:
        recent_changes.append({
            'kind': 'vital',
            'title': 'Останні життєві показники',
            'detail': f'Оновлено {latest.measured_at.strftime("%d.%m.%Y")}',
            'date': latest.measured_at,
        })

    return {
        'latest_vital': latest_payload,
        'trends': {
            'weight': [point(v, 'weight_kg') for v in vitals if v.weight_kg is not None],
            'pulse': [point(v, 'pulse') for v in vitals if v.pulse is not None],
            'spo2': [point(v, 'spo2') for v in vitals if v.spo2 is not None],
            'temperature': [point(v, 'temperature') for v in vitals if v.temperature is not None],
            'systolic': [point(v, 'systolic') for v in vitals if v.systolic is not None],
            'diastolic': [point(v, 'diastolic') for v in vitals if v.diastolic is not None],
        },
        'lab_series': lab_series,
        'abnormal_lab_results': abnormal[:50],
        'alerts': {
            'total': total_alerts,
            'unread': unread_alerts,
            'recent': [serialize_alert(a) for a in recent_alert_rows],
        },
        'recent_changes': recent_changes[:6],
        'counts': {'vitals': len(vitals), 'lab_tests': len(tests), 'imported_documents': imported_documents},
    }
