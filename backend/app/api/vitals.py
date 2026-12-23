from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, VitalMeasurement
from app.schemas import VitalIn, VitalOut
from app.api.deps import current_user
from app.services.audit import audit

router=APIRouter(prefix='/vitals',tags=['Vitals'])

@router.post('',status_code=201,response_model=VitalOut)
def create_vital(data:VitalIn,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=VitalMeasurement(user_id=user.id,**data.model_dump())
    db.add(row); db.flush(); audit(db,user.id,'create','vital',row.id); db.commit(); db.refresh(row); return row

@router.get('',response_model=list[VitalOut])
def list_vitals(limit:int=100,user:User=Depends(current_user),db:Session=Depends(get_db)):
    limit=max(1,min(limit,500))
    return list(db.scalars(select(VitalMeasurement).where(VitalMeasurement.user_id==user.id).order_by(VitalMeasurement.measured_at.desc()).limit(limit)))

@router.delete('/{vital_id}',status_code=204)
def delete_vital(vital_id:int,user:User=Depends(current_user),db:Session=Depends(get_db)):
    row=db.scalar(select(VitalMeasurement).where(VitalMeasurement.id==vital_id,VitalMeasurement.user_id==user.id))
    if not row: raise HTTPException(404,'Measurement not found')
    audit(db,user.id,'delete','vital',row.id); db.delete(row); db.commit()
