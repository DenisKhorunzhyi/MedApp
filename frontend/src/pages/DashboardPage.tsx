import {useQuery} from '@tanstack/react-query'
import {Link} from 'react-router-dom'
import {request} from '../shared/api'
import type {AlertItem,DocumentItem,LabSeries,LabTest} from '../shared/types'

type Summary={
  latest_vital:any
  counts:{vitals:number;lab_tests:number;imported_documents:number}
  abnormal_lab_results:any[]
  alerts:{total:number;unread:number;recent:AlertItem[]}
  recent_changes:{kind:string;title:string;detail:string;date:string}[]
  lab_series:LabSeries[]
}

const statusText=(s:string)=>s==='marked'?'Виражене відхилення':s==='attention'?'Поза референсом':s==='trend'?'Тенденція':s

export function DashboardPage(){
  const {data:s}=useQuery({queryKey:['summary'],queryFn:()=>request<Summary>('/analytics/summary')})
  const {data:docs=[]}=useQuery({queryKey:['documents'],queryFn:()=>request<DocumentItem[]>('/documents')})
  const {data:labs=[]}=useQuery({queryKey:['labs'],queryFn:()=>request<LabTest[]>('/labs/tests')})
  const v=s?.latest_vital
  const pendingDocs=docs.filter(d=>d.analysis_status==='ready').length
  return <>
    <header className="page-header dashboard-header">
      <div><span className="eyebrow">ОГЛЯД</span><h1>Стан медичної історії</h1><p>Останні вимірювання, лабораторні відхилення та зміни, які система знайшла у ваших даних.</p></div>
      <Link className="primary link-as-button" to="/documents">+ Завантажити дослідження</Link>
    </header>

    <section className={`attention-banner ${s?.alerts.unread?'has-alerts':'is-clear'}`}>
      <div>
        <span className="attention-kicker">{s?.alerts.unread?'ПОТРЕБУЄ ПЕРЕГЛЯДУ':'НОВИХ ПОПЕРЕДЖЕНЬ НЕМАЄ'}</span>
        <strong>{s?.alerts.unread?`${s.alerts.unread} непереглянутих подій контролю`:'За поточними даними нових подій не виявлено'}</strong>
        <p>{s?.alerts.unread?'Перегляньте значення поза референтними межами та виявлені послідовні зміни.':'MedScope оновлює огляд після імпорту лабораторних результатів або нових вимірювань.'}</p>
      </div>
      <Link to="/alerts">Відкрити контроль показників →</Link>
    </section>

    <section className="metric-strip">
      <Metric label="Вага" value={v?.weight_kg?`${v.weight_kg} кг`:'—'}/>
      <Metric label="Тиск" value={v?.systolic?`${v.systolic}/${v.diastolic} мм рт. ст.`:'—'}/>
      <Metric label="Пульс" value={v?.pulse?`${v.pulse} уд/хв`:'—'}/>
      <Metric label="SpO₂" value={v?.spo2?`${v.spo2}%`:'—'}/>
      <Metric label="Температура" value={v?.temperature?`${v.temperature} °C`:'—'}/>
    </section>

    {pendingDocs>0&&<section className="workflow-notice"><strong>{pendingDocs} документ{pendingDocs===1?'':'и'} очікують підтвердження</strong><span>Система вже розпізнала показники, але не додає їх до історії без вашої перевірки.</span><Link to="/documents">Перевірити →</Link></section>}

    <div className="dashboard-grid">
      <section className="panel">
        <div className="panel-head"><h2>Що змінилося</h2><span>{s?.recent_changes.length||0} подій</span></div>
        {s?.recent_changes.map((x,i)=><div className="timeline-row" key={`${x.kind}-${i}`}><div className={`timeline-dot ${x.kind}`}></div><div><strong>{x.title}</strong><small>{x.detail}</small><time>{new Date(x.date).toLocaleString('uk-UA')}</time></div></div>)}
        {!s?.recent_changes.length&&<Empty text="Додайте результати досліджень або вимірювання, щоб побачити зміни."/>}
      </section>

      <section className="panel">
        <div className="panel-head"><h2>Останні події контролю</h2><Link to="/alerts">Усі</Link></div>
        {s?.alerts.recent.slice(0,5).map(a=><div className="alert-row" key={a.id}><span className={`alert-marker ${a.severity}`}></span><div className="grow"><strong>{a.title}</strong><small>{a.message}</small></div><span className={`status ${a.severity}`}>{statusText(a.severity)}</span></div>)}
        {!s?.alerts.recent.length&&<Empty text="Сповіщень ще немає."/>}
      </section>

      <section className="panel">
        <div className="panel-head"><h2>Останні лабораторні дослідження</h2><Link to="/labs">Історія</Link></div>
        {labs.slice(0,4).map(t=>{const outside=t.results.filter(r=>r.status!=='normal').length;return <div className="row-item" key={t.id}><div><strong>{t.title}</strong><small>{new Date(t.collected_at).toLocaleDateString('uk-UA')} · {t.lab_name||'лабораторія не вказана'}</small></div><span className={`status ${outside?'attention':'good'}`}>{outside?`${outside} поза референсом`:`${t.results.length} в нормі`}</span></div>})}
        {!labs.length&&<Empty text="Ще немає лабораторних результатів."/>}
      </section>

      <section className="panel">
        <div className="panel-head"><h2>Документи</h2><Link to="/documents">Усі</Link></div>
        {docs.slice(0,5).map(d=><div className="row-item" key={d.id}><div><strong>{d.original_name}</strong><small>{new Date(d.uploaded_at).toLocaleDateString('uk-UA')} · {(d.size_bytes/1024).toFixed(1)} KB</small></div><span className={`status ${d.analysis_status==='imported'?'good':d.analysis_status==='ready'?'attention':'neutral'}`}>{docStatus(d)}</span></div>)}
        {!docs.length&&<Empty text="Завантажених документів немає."/>}
      </section>
    </div>
    <div className="medical-note">MedScope порівнює значення з референтними межами, зазначеними у документі або довіднику. Система не встановлює діагноз і не призначає лікування.</div>
  </>
}

function docStatus(d:DocumentItem){if(d.analysis_status==='imported')return 'Імпортовано';if(d.analysis_status==='ready')return `${d.detected_count} знайдено`;if(d.analysis_status==='no_results')return 'Не розпізнано';return d.extraction_status||'—'}
function Metric({label,value}:{label:string;value:string}){return <div className="metric"><span>{label}</span><strong>{value}</strong></div>}
function Empty({text}:{text:string}){return <div className="empty">{text}</div>}
