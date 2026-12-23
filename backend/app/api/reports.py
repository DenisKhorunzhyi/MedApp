import csv, io
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, VitalMeasurement, LabTest
from app.api.deps import current_user
from app.api.labs import serialize_test
from app.services import reports as report_service

router=APIRouter(prefix='/reports',tags=['Reports'])


def _pdf(data: bytes, filename: str):
    return Response(data,media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename="{filename}"'})


@router.get('/health-summary.pdf')
def health_summary(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return _pdf(report_service.health_summary_pdf(db,user),'medscope-health-summary.pdf')


@router.get('/lab-dynamics.pdf')
def lab_dynamics(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return _pdf(report_service.lab_dynamics_pdf(db,user),'medscope-lab-dynamics.pdf')


@router.get('/vitals-dynamics.pdf')
def vitals_dynamics(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return _pdf(report_service.vitals_dynamics_pdf(db,user),'medscope-vitals-dynamics.pdf')


@router.get('/alerts.pdf')
def deviations(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return _pdf(report_service.alerts_pdf(db,user),'medscope-deviations.pdf')


@router.get('/medical-history.pdf')
def history(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return _pdf(report_service.medical_history_pdf(db,user),'medscope-medical-history.pdf')


@router.get('/health-data.xlsx')
def xlsx_report(user:User=Depends(current_user),db:Session=Depends(get_db)):
    data=report_service.analytical_xlsx(db,user)
    return Response(data,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename="medscope-analytics.xlsx"'})


@router.get('/health-data.csv')
def csv_report(user:User=Depends(current_user),db:Session=Depends(get_db)):
    out=io.StringIO(); w=csv.writer(out,delimiter=';',lineterminator='\n')
    w.writerow(['type','date','name','value','unit','status'])
    for v in db.scalars(select(VitalMeasurement).where(VitalMeasurement.user_id==user.id).order_by(VitalMeasurement.measured_at)).all():
        for key,unit in [('weight_kg','kg'),('systolic','mmHg'),('diastolic','mmHg'),('pulse','bpm'),('spo2','%'),('temperature','°C')]:
            val=getattr(v,key)
            if val is not None: w.writerow(['vital',v.measured_at.isoformat(),key,val,unit,''])
    for t in db.scalars(select(LabTest).where(LabTest.user_id==user.id).order_by(LabTest.collected_at)).all():
        for r in serialize_test(t)['results']:
            w.writerow(['lab',t.collected_at.isoformat(),r['name'],r['value'],r['unit'],r['status']])
    content=out.getvalue().encode('utf-8-sig')
    return StreamingResponse(iter([content]),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=health-data.csv'})
