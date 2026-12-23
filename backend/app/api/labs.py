from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, LabIndicatorDefinition, LabTest, LabResult
from app.schemas import IndicatorOut, LabTestIn
from app.api.deps import current_user
from app.services.audit import audit
from app.services.alerts import range_status, severity_for, create_alerts_for_lab_test, remove_alerts_for_lab_test

router = APIRouter(prefix='/labs', tags=['Laboratory'])


def serialize_test(test: LabTest):
    results = []
    for r in test.results:
        low = r.ref_min_override if r.ref_min_override is not None else r.indicator.ref_min
        high = r.ref_max_override if r.ref_max_override is not None else r.indicator.ref_max
        unit = r.unit_override or r.indicator.unit
        status = range_status(r.value, low, high)
        severity = severity_for(r.value, r.indicator, low, high)
        results.append({
            'id': r.id,
            'indicator_id': r.indicator_id,
            'code': r.indicator.code,
            'name': r.indicator.name,
            'value': r.value,
            'unit': unit,
            'ref_min': low,
            'ref_max': high,
            'status': status,
            'severity': severity,
            'note': r.note,
        })
    return {
        'id': test.id,
        'title': test.title,
        'lab_name': test.lab_name,
        'collected_at': test.collected_at,
        'created_at': test.created_at,
        'source_document_id': test.source_document_id,
        'results': results,
    }


@router.get('/indicators', response_model=list[IndicatorOut])
def indicators(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(LabIndicatorDefinition).where(LabIndicatorDefinition.active == True).order_by(LabIndicatorDefinition.category, LabIndicatorDefinition.name)))


@router.post('/tests', status_code=201)
def create_test(data: LabTestIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    test = LabTest(user_id=user.id, title=data.title, lab_name=data.lab_name, collected_at=data.collected_at)
    db.add(test)
    db.flush()
    for item in data.results:
        ind = db.get(LabIndicatorDefinition, item.indicator_id)
        if not ind or not ind.active:
            raise HTTPException(400, f'Invalid indicator {item.indicator_id}')
        db.add(LabResult(lab_test_id=test.id, **item.model_dump()))
    db.flush()
    # Reload with selectin/joined relationships after the result rows exist.
    test = db.scalar(select(LabTest).where(LabTest.id == test.id))
    create_alerts_for_lab_test(db, test)
    audit(db, user.id, 'create', 'lab_test', test.id)
    db.commit()
    test = db.scalar(select(LabTest).where(LabTest.id == test.id))
    return serialize_test(test)


@router.get('/tests')
def list_tests(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(LabTest).where(LabTest.user_id == user.id).order_by(LabTest.collected_at.desc())).all()
    return [serialize_test(x) for x in rows]


@router.get('/tests/{test_id}')
def get_test(test_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    test = db.scalar(select(LabTest).where(LabTest.id == test_id, LabTest.user_id == user.id))
    if not test:
        raise HTTPException(404, 'Lab test not found')
    return serialize_test(test)


@router.get('/indicators/{indicator_id}/history')
def indicator_history(indicator_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ind = db.get(LabIndicatorDefinition, indicator_id)
    if not ind:
        raise HTTPException(404, 'Indicator not found')
    rows = db.execute(
        select(LabTest, LabResult)
        .join(LabResult, LabResult.lab_test_id == LabTest.id)
        .where(LabTest.user_id == user.id, LabResult.indicator_id == indicator_id)
        .order_by(LabTest.collected_at.asc())
    ).all()
    points = []
    for test, result in rows:
        low = result.ref_min_override if result.ref_min_override is not None else ind.ref_min
        high = result.ref_max_override if result.ref_max_override is not None else ind.ref_max
        points.append({
            'date': test.collected_at,
            'value': result.value,
            'unit': result.unit_override or ind.unit,
            'ref_min': low,
            'ref_max': high,
            'status': range_status(result.value, low, high),
            'test_id': test.id,
            'title': test.title,
        })
    return {'indicator': IndicatorOut.model_validate(ind), 'points': points}


@router.delete('/tests/{test_id}', status_code=204)
def delete_test(test_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    test = db.scalar(select(LabTest).where(LabTest.id == test_id, LabTest.user_id == user.id))
    if not test:
        raise HTTPException(404, 'Lab test not found')
    remove_alerts_for_lab_test(db, user.id, test.id)
    audit(db, user.id, 'delete', 'lab_test', test.id)
    db.delete(test)
    db.commit()
