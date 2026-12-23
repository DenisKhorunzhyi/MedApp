from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update, func
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, Alert, LabTest, LabResult, LabIndicatorDefinition
from app.api.deps import current_user
from app.services.alerts import serialize_alert

router = APIRouter(prefix='/alerts', tags=['Alerts'])


def _serialize_with_source(db: Session, alert: Alert) -> dict:
    payload = serialize_alert(alert)
    source = None
    if alert.source_type == 'lab_test' and alert.source_id and alert.indicator_id:
        row = db.execute(
            select(LabTest, LabResult, LabIndicatorDefinition)
            .join(LabResult, LabResult.lab_test_id == LabTest.id)
            .join(LabIndicatorDefinition, LabIndicatorDefinition.id == LabResult.indicator_id)
            .where(LabTest.id == alert.source_id, LabResult.indicator_id == alert.indicator_id)
        ).first()
        if row:
            test, result, indicator = row
            low = result.ref_min_override if result.ref_min_override is not None else indicator.ref_min
            high = result.ref_max_override if result.ref_max_override is not None else indicator.ref_max
            source = {
                'test_id': test.id,
                'test_title': test.title,
                'lab_name': test.lab_name,
                'collected_at': test.collected_at,
                'indicator_name': indicator.name,
                'indicator_code': indicator.code,
                'value': result.value,
                'unit': result.unit_override or indicator.unit,
                'ref_min': low,
                'ref_max': high,
            }
    payload['source'] = source
    return payload


@router.get('/summary')
def control_summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    deviations = db.scalar(select(func.count()).select_from(Alert).where(Alert.user_id == user.id, Alert.kind == 'lab_range')) or 0
    trends = db.scalar(select(func.count()).select_from(Alert).where(Alert.user_id == user.id, Alert.kind == 'lab_trend')) or 0
    needs_review = db.scalar(select(func.count()).select_from(Alert).where(Alert.user_id == user.id, Alert.read_at.is_(None))) or 0
    return {'deviations': deviations, 'trends': trends, 'needs_review': needs_review, 'total': deviations + trends}


@router.get('')
def list_alerts(unread_only: bool = False, limit: int = 200, user: User = Depends(current_user), db: Session = Depends(get_db)):
    stmt = select(Alert).where(Alert.user_id == user.id)
    if unread_only:
        stmt = stmt.where(Alert.read_at.is_(None))
    rows = db.scalars(stmt.order_by(Alert.created_at.desc()).limit(max(1, min(limit, 500)))).all()
    return [_serialize_with_source(db, a) for a in rows]


@router.patch('/{alert_id}/read')
def mark_read(alert_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(Alert).where(Alert.id == alert_id, Alert.user_id == user.id))
    if not row:
        raise HTTPException(404, 'Alert not found')
    if row.read_at is None:
        row.read_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(row)
    return _serialize_with_source(db, row)


@router.post('/read-all')
def mark_all_read(user: User = Depends(current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.execute(update(Alert).where(Alert.user_id == user.id, Alert.read_at.is_(None)).values(read_at=now))
    db.commit()
    return {'status': 'ok', 'read_at': now}
