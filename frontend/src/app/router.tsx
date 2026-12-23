import {createBrowserRouter} from 'react-router-dom'
import {Protected} from './Protected'
import {AppShell} from './AppShell'
import {LoginPage} from '../pages/LoginPage'
import {RegisterPage} from '../pages/RegisterPage'
import {DashboardPage} from '../pages/DashboardPage'
import {VitalsPage} from '../pages/VitalsPage'
import {LabsPage} from '../pages/LabsPage'
import {DocumentsPage} from '../pages/DocumentsPage'
import {AnalyticsPage} from '../pages/AnalyticsPage'
import {AlertsPage} from '../pages/AlertsPage'
import {ReportsPage} from '../pages/ReportsPage'
import {ProfilePage} from '../pages/ProfilePage'
import {UsersPage} from '../pages/admin/UsersPage'
import {IndicatorsPage} from '../pages/admin/IndicatorsPage'
import {AuditPage} from '../pages/admin/AuditPage'

const shell=<Protected><AppShell/></Protected>
export const router=createBrowserRouter([
  {path:'/login',element:<LoginPage/>},
  {path:'/register',element:<RegisterPage/>},
  {path:'/',element:shell,children:[
    {index:true,element:<DashboardPage/>},
    {path:'vitals',element:<VitalsPage/>},
    {path:'labs',element:<LabsPage/>},
    {path:'documents',element:<DocumentsPage/>},
    {path:'analytics',element:<AnalyticsPage/>},
    {path:'alerts',element:<AlertsPage/>},
    {path:'reports',element:<ReportsPage/>},
    {path:'profile',element:<ProfilePage/>},
    {path:'admin/users',element:<Protected admin><UsersPage/></Protected>},
    {path:'admin/indicators',element:<Protected admin><IndicatorsPage/></Protected>},
    {path:'admin/audit',element:<Protected admin><AuditPage/></Protected>},
  ]}
])
