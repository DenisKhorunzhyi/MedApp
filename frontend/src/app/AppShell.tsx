import {NavLink,Outlet} from 'react-router-dom'
import {useAuth} from './AuthContext'

const patient=[
  ['/','Огляд'],
  ['/documents','Документи'],
  ['/labs','Аналізи'],
  ['/vitals','Показники'],
  ['/analytics','Динаміка'],
  ['/alerts','Контроль показників'],
  ['/reports','Звіти'],
  ['/profile','Профіль'],
]
const admin=[['/admin/users','Користувачі'],['/admin/indicators','Довідник аналізів'],['/admin/audit','Журнал подій']]

export function AppShell(){
  const {user,logout}=useAuth()
  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">M</span><div><strong>MedScope</strong><small>персональна медична історія</small></div></div>
      <nav>
        {patient.map(([to,label])=><NavLink key={to} to={to} end={to==='/' }>{label}</NavLink>)}
        {user?.role==='ADMIN'&&<><div className="nav-heading">Адміністрування</div>{admin.map(([to,label])=><NavLink key={to} to={to}>{label}</NavLink>)}</>}
      </nav>
      <div className="sidebar-user"><div><strong>{user?.email}</strong><small>{user?.role}</small></div><button className="link-button" onClick={logout}>Вийти</button></div>
    </aside>
    <main className="main"><Outlet/></main>
  </div>
}
