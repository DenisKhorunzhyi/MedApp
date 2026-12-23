import {useMemo,useState} from 'react'
import {useMutation,useQuery,useQueryClient} from '@tanstack/react-query'
import {Link,useNavigate} from 'react-router-dom'
import {request} from '../shared/api'
import type {AlertItem} from '../shared/types'

type Summary={deviations:number;trends:number;needs_review:number;total:number}
type Tab='all'|'deviation'|'trend'

export function AlertsPage(){
  const qc=useQueryClient();const navigate=useNavigate()
  const [tab,setTab]=useState<Tab>('all');const [needsReviewOnly,setNeedsReviewOnly]=useState(false)
  const {data=[]}=useQuery({queryKey:['alerts'],queryFn:()=>request<AlertItem[]>('/alerts')})
  const {data:summary}=useQuery({queryKey:['alert-summary'],queryFn:()=>request<Summary>('/alerts/summary')})
  const read=useMutation({mutationFn:(id:number)=>request(`/alerts/${id}/read`,{method:'PATCH'}),onSuccess:()=>refresh()})
  const all=useMutation({mutationFn:()=>request('/alerts/read-all',{method:'POST'}),onSuccess:()=>refresh()})
  function refresh(){qc.invalidateQueries({queryKey:['alerts']});qc.invalidateQueries({queryKey:['alert-summary']});qc.invalidateQueries({queryKey:['summary']})}
  const filtered=useMemo(()=>data.filter(a=>{
    if(needsReviewOnly&&a.read_at)return false
    if(tab==='deviation'&&a.kind!=='lab_range')return false
    if(tab==='trend'&&a.kind!=='lab_trend')return false
    return true
  }),[data,tab,needsReviewOnly])

  return <>
    <header className="page-header"><div><span className="eyebrow">КОНТРОЛЬ ПОКАЗНИКІВ</span><h1>Що потребує уваги</h1><p>Тут MedScope збирає два типи фактів: значення поза збереженими референтними межами та послідовні зміни показників у часі.</p></div></header>

    <div className="control-summary-grid">
      <button className={`control-stat ${tab==='deviation'?'active':''}`} onClick={()=>setTab('deviation')}><small>Поза референсом</small><strong>{summary?.deviations??0}</strong><span>лабораторних відхилень</span></button>
      <button className={`control-stat ${tab==='trend'?'active':''}`} onClick={()=>setTab('trend')}><small>Тенденції</small><strong>{summary?.trends??0}</strong><span>послідовних змін</span></button>
      <button className={`control-stat ${needsReviewOnly?'active':''}`} onClick={()=>setNeedsReviewOnly(v=>!v)}><small>Потребують перегляду</small><strong>{summary?.needs_review??0}</strong><span>ще не переглянуто</span></button>
    </div>

    <section className="panel alerts-panel">
      <div className="alerts-toolbar"><div><strong>Контроль показників</strong><small>{filtered.length} записів у поточному перегляді</small></div><div className="button-row"><div className="segmented"><button className={tab==='all'?'active':''} onClick={()=>setTab('all')}>Усі</button><button className={tab==='deviation'?'active':''} onClick={()=>setTab('deviation')}>Відхилення</button><button className={tab==='trend'?'active':''} onClick={()=>setTab('trend')}>Тенденції</button></div><label className="inline-toggle"><input type="checkbox" checked={needsReviewOnly} onChange={e=>setNeedsReviewOnly(e.target.checked)}/> Лише непереглянуті</label><button className="secondary small" onClick={()=>all.mutate()} disabled={!summary?.needs_review}>Позначити всі переглянутими</button></div></div>
      <div className="alert-list">{filtered.map(a=><article className={`alert-item control-alert ${a.read_at?'read':''}`} key={a.id}>
        <span className={`alert-marker large ${a.severity}`}></span>
        <div className="grow">
          <div className="alert-title-line"><strong>{a.title}</strong><span className={`status ${a.severity}`}>{severityName(a.severity)}</span></div>
          {a.source&&<div className="alert-fact-row"><b>{a.source.value} {a.source.unit}</b><span>Референс: {a.source.ref_min??'—'} – {a.source.ref_max??'—'} {a.source.unit}</span><span>{new Date(a.source.collected_at).toLocaleDateString('uk-UA')} · {a.source.test_title}</span></div>}
          <p>{a.message}</p><small>{kindName(a.kind)} · створено {new Date(a.created_at).toLocaleString('uk-UA')}</small>
          <div className="button-row alert-actions">{a.source?.test_id&&<button className="secondary small" onClick={()=>navigate(`/labs?test=${a.source!.test_id}`)}>Відкрити аналіз</button>}{!a.read_at&&<button className="secondary small" onClick={()=>read.mutate(a.id)}>Позначити переглянутим</button>}</div>
        </div>
      </article>)}</div>
      {!filtered.length&&<div className="control-empty"><strong>{data.length?'За цим фільтром записів немає.':'Наразі система не виявила показників, які потребують уваги.'}</strong><p>{data.length?'Спробуйте змінити фільтр.':'Після імпорту лабораторних результатів тут з’являться значення поза референтними межами та послідовні тенденції за повторними дослідженнями.'}</p><div className="button-row"><Link className="secondary link-as-button" to="/labs">Переглянути аналізи</Link><Link className="primary link-as-button" to="/documents">Завантажити документ</Link></div></div>}
    </section>
    <div className="medical-note">Цей розділ не встановлює діагноз. Він показує лише фактичне співвідношення зі збереженими референтними межами та напрямок зміни повторних значень.</div>
  </>
}
function severityName(v:string){return v==='marked'?'Виражене':v==='attention'?'Поза референсом':v==='trend'?'Тенденція':v}
function kindName(v:string){return v==='lab_range'?'Відхилення від референсу':v==='lab_trend'?'Динаміка показника':v}
