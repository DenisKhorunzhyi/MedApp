import {Navigate} from 'react-router-dom'
import {ReactNode} from 'react'
import {useAuth} from './AuthContext'
export function Protected({children,admin=false}:{children:ReactNode;admin?:boolean}){const {user,loading}=useAuth();if(loading)return <div className="center-screen">Завантаження…</div>;if(!user)return <Navigate to="/login" replace/>;if(admin&&user.role!=='ADMIN')return <Navigate to="/" replace/>;return children}
