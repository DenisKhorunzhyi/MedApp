from __future__ import annotations

from datetime import datetime
from sqlalchemy import select, delete
from sqlalchemy.orm import Session
from app.models import Alert, LabResult, LabTest, LabIndicatorDefinition


def range_status(value: float, low: float | None, high: float | None) -> str:
    if low is not None and value < low:
        return 'low'
    if high is not None and value > high:
        return 'high'
    return 'normal'


def severity_for(value: float, indicator: LabIndicatorDefinition, low: float | None, high: float | None) -> str:
    status = range_status(value, low, high)
    if status == 'normal':
        return 'normal'
    if status == 'low' and indicator.marked_low is not None and value <= indicator.marked_low:
        return 'marked'
    if status == 'high' and indicator.marked_high is not None and value >= indicator.marked_high:
        return 'marked'
    return 'attention'


def _fmt(value: float | None) -> str:
    if value is None:
        return '—'
    return f'{value:g}'


def _alert_exists(db: Session, user_id: int, kind: str, source_id: int, indicator_id: int) -> bool:
    return db.scalar(
        select(Alert.id).where(
            Alert.user_id == user_id,
            Alert.kind == kind,
            Alert.source_id == source_id,
            Alert.indicator_id == indicator_id,
        )
    ) is not None


def create_alerts_for_lab_test(db: Session, test: LabTest) -> list[Alert]:
    """Create factual range and directional trend alerts for one laboratory test."""
    created: list[Alert] = []
    db.flush()
    for result in test.results:
        indicator = result.indicator
        low = result.ref_min_override if result.ref_min_override is not None else indicator.ref_min
        high = result.ref_max_override if result.ref_max_override is not None else indicator.ref_max
        unit = result.unit_override or indicator.unit
        status = range_status(result.value, low, high)
        severity = severity_for(result.value, indicator, low, high)
        if status != 'normal' and not _alert_exists(db, test.user_id, 'lab_range', test.id, indicator.id):
            direction = 'нижче' if status == 'low' else 'вище'
            alert = Alert(
                user_id=test.user_id,
                kind='lab_range',
                severity=severity,
                title=f'{indicator.name}: {direction} референтного діапазону',
                message=(
                    f'{indicator.name}: {_fmt(result.value)} {unit} — {direction} встановленого '
                    f'референтного діапазону {_fmt(low)}–{_fmt(high)} {unit}. '
                    'Це позначення не є діагнозом.'
                ),
                source_type='lab_test',
                source_id=test.id,
                indicator_id=indicator.id,
            )
            db.add(alert)
            created.append(alert)

        trend = detect_indicator_trend(db, test.user_id, indicator.id)
        if trend and not _alert_exists(db, test.user_id, 'lab_trend', test.id, indicator.id):
            direction_ua = 'знижується' if trend['direction'] == 'down' else 'зростає'
            arrow_values = ' → '.join(_fmt(x['value']) for x in trend['points'])
            alert = Alert(
                user_id=test.user_id,
                kind='lab_trend',
                severity='trend',
                title=f'{indicator.name}: послідовна зміна',
                message=(
                    f'{indicator.name} послідовно {direction_ua} у трьох останніх дослідженнях: '
                    f'{arrow_values} {unit}. Система показує лише напрямок зміни без медичної інтерпретації.'
                ),
                source_type='lab_test',
                source_id=test.id,
                indicator_id=indicator.id,
            )
            db.add(alert)
            created.append(alert)
    return created


def detect_indicator_trend(db: Session, user_id: int, indicator_id: int) -> dict | None:
    rows = db.execute(
        select(LabTest.collected_at, LabResult.value)
        .join(LabResult, LabResult.lab_test_id == LabTest.id)
        .where(LabTest.user_id == user_id, LabResult.indicator_id == indicator_id)
        .order_by(LabTest.collected_at.desc(), LabResult.id.desc())
        .limit(3)
    ).all()
    if len(rows) < 3:
        return None
    points = [{'date': row[0], 'value': float(row[1])} for row in reversed(rows)]
    values = [x['value'] for x in points]
    if values[0] < values[1] < values[2]:
        return {'direction': 'up', 'points': points}
    if values[0] > values[1] > values[2]:
        return {'direction': 'down', 'points': points}
    return None


def remove_alerts_for_lab_test(db: Session, user_id: int, test_id: int) -> None:
    db.execute(delete(Alert).where(Alert.user_id == user_id, Alert.source_type == 'lab_test', Alert.source_id == test_id))


def serialize_alert(a: Alert) -> dict:
    return {
        'id': a.id,
        'kind': a.kind,
        'severity': a.severity,
        'title': a.title,
        'message': a.message,
        'source_type': a.source_type,
        'source_id': a.source_id,
        'indicator_id': a.indicator_id,
        'created_at': a.created_at,
        'read_at': a.read_at,
    }
