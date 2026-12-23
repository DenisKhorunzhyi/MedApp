from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, PatientProfile
from app.schemas import ProfileOut, ProfileUpdate
from app.api.deps import current_user
from app.services.audit import audit

router=APIRouter(prefix='/profile',tags=['Profile'])

@router.get('',response_model=ProfileOut)
def get_profile(user:User=Depends(current_user),db:Session=Depends(get_db)):
    return user.profile

@router.put('',response_model=ProfileOut)
def update_profile(data:ProfileUpdate,user:User=Depends(current_user),db:Session=Depends(get_db)):
    profile=db.query(PatientProfile).filter(PatientProfile.user_id==user.id).one()
    for k,v in data.model_dump().items(): setattr(profile,k,v)
    audit(db,user.id,'update_profile','patient_profile',profile.id)
    db.commit(); db.refresh(profile)
    return profile
