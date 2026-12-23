from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, LabIndicatorDefinition, AuditLog
from app.schemas import IndicatorIn, IndicatorOut
from app.api.deps import admin_user
from app.services.audit import audit

router=APIRouter(prefix='/admin',tags=['Admin'])

@router.get('/users')
def users(admin:User=Depends(admin_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(User).order_by(User.created_at.desc())).all()
    return [{'id':u.id,'email':u.email,'role':u.role,'is_active':u.is_active,'created_at':u.created_at,'name':f'{u.profile.first_name} {u.profile.last_name}'.strip() if u.profile else ''} for u in rows]

@router.patch('/users/{user_id}/active')
def set_active(user_id:int,active:bool,admin:User=Depends(admin_user),db:Session=Depends(get_db)):
    u=db.get(User,user_id)
    if not u: raise HTTPException(404,'User not found')
    if u.id==admin.id and not active: raise HTTPException(400,'Cannot disable current admin')
    u.is_active=active; audit(db,admin.id,'set_active','user',u.id,{'active':active}); db.commit(); return {'id':u.id,'is_active':u.is_active}

@router.get('/indicators',response_model=list[IndicatorOut])
def all_indicators(admin:User=Depends(admin_user),db:Session=Depends(get_db)):
    return list(db.scalars(select(LabIndicatorDefinition).order_by(LabIndicatorDefinition.category,LabIndicatorDefinition.name)))

@router.post('/indicators',status_code=201,response_model=IndicatorOut)
def create_indicator(data:IndicatorIn,admin:User=Depends(admin_user),db:Session=Depends(get_db)):
    if db.scalar(select(LabIndicatorDefinition).where(LabIndicatorDefinition.code==data.code.upper())): raise HTTPException(409,'Code already exists')
    row=LabIndicatorDefinition(**data.model_dump()); row.code=row.code.upper(); db.add(row); db.flush(); audit(db,admin.id,'create','indicator',row.id); db.commit(); db.refresh(row); return row

@router.put('/indicators/{indicator_id}',response_model=IndicatorOut)
def update_indicator(indicator_id:int,data:IndicatorIn,admin:User=Depends(admin_user),db:Session=Depends(get_db)):
    row=db.get(LabIndicatorDefinition,indicator_id)
    if not row: raise HTTPException(404,'Indicator not found')
    for k,v in data.model_dump().items(): setattr(row,k,v)
    row.code=row.code.upper(); audit(db,admin.id,'update','indicator',row.id); db.commit(); db.refresh(row); return row

@router.get('/audit')
def audit_log(limit:int=200,admin:User=Depends(admin_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(max(1,min(limit,1000)))).all()
    return [{'id':x.id,'user_id':x.user_id,'action':x.action,'entity_type':x.entity_type,'entity_id':x.entity_id,'details':x.details,'created_at':x.created_at} for x in rows]
