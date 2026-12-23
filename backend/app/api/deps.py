from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models import User
from app.core.security import decode_access_token

bearer=HTTPBearer(auto_error=False)

def current_user(creds:HTTPAuthorizationCredentials|None=Depends(bearer), db:Session=Depends(get_db)) -> User:
    if not creds:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Authentication required')
    payload=decode_access_token(creds.credentials)
    user=db.get(User,int(payload['sub']))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Inactive or missing user')
    return user

def admin_user(user:User=Depends(current_user)) -> User:
    if user.role!='ADMIN':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Admin role required')
    return user
