import hashlib
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User, PatientProfile, RefreshToken
from app.schemas import RegisterIn, LoginIn, RefreshIn, TokenOut, UserOut
from app.core.security import hash_password, verify_password, create_access_token, new_refresh_token
from app.api.deps import current_user
from app.services.audit import audit

router=APIRouter(prefix='/auth', tags=['Auth'])

def issue_tokens(db:Session,user:User)->TokenOut:
    raw,hsh,expires=new_refresh_token()
    db.add(RefreshToken(user_id=user.id,token_hash=hsh,expires_at=expires))
    db.commit()
    return TokenOut(access_token=create_access_token(user.id,user.role), refresh_token=raw)

@router.post('/register',status_code=201,response_model=UserOut)
def register(data:RegisterIn,db:Session=Depends(get_db)):
    email=data.email.lower().strip()
    if db.scalar(select(User).where(User.email==email)):
        raise HTTPException(status_code=409,detail='Email already registered')
    user=User(email=email,password_hash=hash_password(data.password),role='PATIENT')
    db.add(user); db.flush()
    db.add(PatientProfile(user_id=user.id,first_name=data.first_name,last_name=data.last_name))
    audit(db,user.id,'register','user',user.id)
    db.commit(); db.refresh(user)
    return user

@router.post('/login',response_model=TokenOut)
def login(data:LoginIn,db:Session=Depends(get_db)):
    user=db.scalar(select(User).where(User.email==data.email.lower().strip()))
    if not user or not user.is_active or not verify_password(data.password,user.password_hash):
        raise HTTPException(status_code=401,detail='Invalid credentials')
    audit(db,user.id,'login','user',user.id); db.commit()
    return issue_tokens(db,user)

@router.post('/refresh',response_model=TokenOut)
def refresh(data:RefreshIn,db:Session=Depends(get_db)):
    h=hashlib.sha256(data.refresh_token.encode()).hexdigest()
    token=db.scalar(select(RefreshToken).where(RefreshToken.token_hash==h))
    if not token or token.revoked or token.expires_at <= datetime.utcnow():
        raise HTTPException(status_code=401,detail='Invalid refresh token')
    user=db.get(User,token.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=401,detail='Inactive user')
    token.revoked=True; db.commit()
    return issue_tokens(db,user)

@router.get('/me',response_model=UserOut)
def me(user:User=Depends(current_user)):
    return user
